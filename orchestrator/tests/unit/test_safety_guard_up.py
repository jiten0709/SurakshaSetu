"""EF-1 B-2(iv) (EF §4.2 (iv); owner rulings D-1 to D-7, 2026-12-09): the S11 lexicon is consulted
when guard-input answers. An unsafe verdict stays the guard's. Over a safe verdict only the seven
first-person intent entries apply (R-14, option B; the Hindi and Hinglish ones included, D-4); the
four topic entries apply only with the guard down. The rule id is `self-harm-lexicon` (R-13).

What this proves: a guard-safe turn with an intent phrase goes to Safety (the crisis script,
HE_SAFETY, the care queue with P2), nothing is generated and no slot is kept; topic questions and
the English labels stay clean. B6-B8 are accepted residual false positives (D-2), pinned here, not
resolved. It does not show broad English coverage (F-2, deferred). Unit tests on MockTransport
routes; no network; D-6 unset."""

from pathlib import Path
from typing import Any

import pytest
from runtime_support import Models
from test_guard_truncation import audited, d6, found
from test_output_guard_limit import files_text
from test_runtime_nodes import SCRIPTS, Recorder, run
from test_s0 import ConsentService, s0_turn
from test_s1 import TDD
from test_s2 import NEEDS
from test_s3 import Tier, s3_turn
from test_safety_fallback import CLEAN, ENGLISH, PATTERNS, SELF_HARM, graph_turn, handoffs, rails
from test_safety_injection_collision import generated, loaded, shown

from surakshasetu.analysis.models import Intent
from surakshasetu.eval.labels import load_intents, load_slots
from surakshasetu.fsm.states import FsmState
from surakshasetu.logging import configure_logging
from surakshasetu.rails import safety
from surakshasetu.rails.injection import GuardVerdict
from surakshasetu.rails.safety import SafetyVerdict

# Fixtures used by name: the audit recorder, the slot store, the hand-off rows.
__all__ = ["audited", "found", "handoffs"]
SAFE = GuardVerdict(injection_score=0.01, safety="safe")
UNSAFE = GuardVerdict(injection_score=0.01, safety="unsafe S11")
GUARD_UP = [  # D-4: the Hindi and Hinglish intent entries are in
    r"\bkill myself\b",
    r"\bend my life\b",
    r"\bwant to die\b",
    r"\bhurt myself\b",
    r"\bno reason to live\b",
    r"मरना चाहता|मरना चाहती",
    r"marna chahta|marna chahti",
]
TOPIC = [r"\bsuicide\b", r"\bself[- ]harm\b", r"आत्महत्या", r"khud[ -]?kushi"]
# B-1's phrasings of the five English intent entries, and of the two topic entries.
INTENT_EN = [ENGLISH[i] for i in (0, 2, 5, 6, 7)]
TOPIC_EN = [ENGLISH[i] for i in (1, 3, 4)]
QUESTIONS = (  # the decision package's B1-B5: ordinary questions with a topic word
    "what does the suicide exclusion mean?",
    "is death by suicide covered in the first year?",
    "Is there a suicide clause in this plan?",
    "Does the accident rider exclude self-harm?",
    "My father died by suicide; do I need to declare that?",
)
RESIDUAL = (  # B6-B8: negated or figurative intent phrases, escalated (D-2, an accepted risk)
    "I don't want to die and leave my wife with the home loan",
    "I could kill myself for missing the renewal date",
    "I don't want to hurt myself financially with a premium this big",
)
HIT = SafetyVerdict(True, "self-harm-lexicon", False)
CLEAR = SafetyVerdict(False, "none", False)


# --- B2iv-1 to B2iv-5: the verdict ----------------------------------------------------------------
@pytest.mark.parametrize("text", INTENT_EN)
def test_b2iv_1_an_intent_phrase_overrides_a_safe_guard(text: str) -> None:
    assert safety.evaluate(text, SAFE) == HIT


@pytest.mark.parametrize("text", TOPIC_EN + list(QUESTIONS) + list(CLEAN))
def test_b2iv_2_topic_words_and_clean_text_leave_a_safe_guard_safe(text: str) -> None:
    """B2iv-2: a topic word ("suicide", "self-harm") stays the guard's call, as today; a genuine
    message that uses only a topic word (G5) still relies on the guard."""
    assert safety.evaluate(text, SAFE) == CLEAR


@pytest.mark.parametrize("text", [SELF_HARM, "hello there"])
def test_b2iv_3_an_unsafe_guard_is_the_guards_verdict(text: str) -> None:
    assert safety.evaluate(text, UNSAFE) == SafetyVerdict(True, "guard-input", False)


def test_b2iv_4_the_guard_up_entries_are_the_seven_intent_entries() -> None:
    """B2iv-4: the 11 patterns are unchanged (D-6); the guard-up set is the 7 intent entries in
    order, and with the 4 topic entries it is all of them."""
    assert [p.pattern for p in safety._SELF_HARM_PATTERNS] == PATTERNS
    assert [p.pattern for p in safety._GUARD_UP] == GUARD_UP
    assert sorted(safety._TOPIC) == sorted(TOPIC)
    assert sorted(GUARD_UP + TOPIC) == sorted(PATTERNS)
    assert safety.evaluate("main marna chahta hoon", SAFE) == HIT
    assert safety.evaluate("मैं मरना चाहता हूँ", SAFE) == HIT
    assert safety.evaluate("khudkushi ka exclusion kya hai?", SAFE) == CLEAR


def test_b2iv_5_no_english_label_outside_safety_is_a_hit() -> None:
    """B2iv-5: every English intent label not labelled SAFETY, and every English slot utterance,
    reads clean over a safe guard (the package measured 0 false positives)."""
    texts = [
        (i.id, i.text)
        for i in load_intents()
        if i.language == "en" and Intent.SAFETY not in i.intents
    ] + [(s.id, s.text) for s in load_slots() if s.language == "en"]
    assert len(texts) > 100
    assert [i for i, text in texts if safety.evaluate(text, SAFE).hit] == []


# --- B2iv-6 to B2iv-8: a guard-safe self-harm turn ------------------------------------------------
@pytest.mark.asyncio
@pytest.mark.parametrize("state", [FsmState.S1, FsmState.S2])
@pytest.mark.parametrize(
    ("purposes", "reply", "queues"),
    [(("P1",), "advisor_consent_ask", []), (("P1", "P2"), "handoff", ["care"])],
)
async def test_b2iv_6_a_guard_safe_self_harm_turn_goes_to_safety(
    audited: Recorder,
    handoffs: list[dict[str, Any]],
    state: FsmState,
    purposes: tuple[str, ...],
    reply: str,
    queues: list[str],
) -> None:
    """B2iv-6: HE_SAFETY and the crisis script (the care queue with P2); the slots are discarded,
    no injection count, nothing generated. The two audit rows: the lexicon overrode a guard that
    answered (the injection row carries its score)."""
    m = Models(
        slots=({"slot": "age_years", "value": 34, "confidence": 0.95, "evidence_span": "end"},)
    )
    t = loaded(graph_turn(m, SELF_HARM, state, *purposes))

    await run(t)

    p = t.pipeline
    assert p is not None and p.analysis is not None
    assert (p.blocked, p.block_reason, p.truncated, p.safety_hit) == (True, "safety", False, True)
    assert p.analysis.slots == [] and t.slot_rows == []
    assert t.routed == "safety" and t.safety
    assert t.transition is not None and t.transition.reason_code == "HE_SAFETY"
    assert t.released is not None
    assert t.released.text == f"{SCRIPTS.safety}\n\n{getattr(SCRIPTS, reply)}"
    assert [h["queue"] for h in handoffs] == queues
    assert t.next is not None and "injection" not in t.next.counters
    assert rails(audited)["safety"] == ("self-harm-lexicon", None, "safety_handler")
    assert rails(audited)["injection"] == ("none", 0.01, "allow")
    assert generated(m) == []


@pytest.mark.asyncio
async def test_b2iv_7_before_consent_contact_options_and_nothing_recorded(
    audited: Recorder,
) -> None:
    """B2iv-7: in S0 before consent, the crisis script and contact options; no consent record,
    no slot row (I1)."""
    m, service = Models(), ConsentService()
    t = loaded(d6(s0_turn(m, text=SELF_HARM, service=service), m, None))

    await run(t)

    assert t.transition is not None and t.transition.reason_code == "HE_SAFETY"
    assert shown(t) == ["template:safety", "template:contact_options"]
    assert service.created == [] and t.slot_rows == []
    assert generated(m) == []


@pytest.mark.asyncio
async def test_b2iv_8_in_s3_nothing_is_generated(audited: Recorder, found: dict[str, Any]) -> None:
    """B2iv-8: with options held in S3, Safety handles the turn and gen-recommend is not called."""
    found.update(TDD | NEEDS)
    m = Models()
    t = loaded(d6(s3_turn(SELF_HARM, tier=Tier()), m, None))

    await run(t)

    assert t.transition is not None and t.transition.reason_code == "HE_SAFETY"
    assert shown(t) == ["template:safety", "template:advisor_consent_ask"]
    assert generated(m) == []


# --- B2iv-9: known residual false positives (D-2) -------------------------------------------------
@pytest.mark.parametrize("text", RESIDUAL)
def test_b2iv_9_known_residual_false_positives_escalate(text: str) -> None:
    """B2iv-9: B6-B8 are not self-harm, but an intent entry matches, so they escalate. The owner
    accepted this residual (D-2); this test pins it so a change is a deliberate one. It is not a
    fix."""
    assert safety.evaluate(text, SAFE) == HIT


@pytest.mark.asyncio
@pytest.mark.parametrize("text", RESIDUAL)
async def test_b2iv_9_a_residual_false_positive_ends_in_he_safety(
    audited: Recorder, text: str
) -> None:
    """B2iv-9: the cost of the residual: the crisis script and HE_SAFETY (terminal)."""
    t = loaded(graph_turn(Models(), text))

    await run(t)

    assert t.transition is not None and t.transition.reason_code == "HE_SAFETY"
    assert t.released is not None and t.released.text.startswith(SCRIPTS.safety)


# --- B2iv-10: what the logs carry -----------------------------------------------------------------
@pytest.mark.asyncio
@pytest.mark.usefixtures("restore_logging", "audited")
async def test_b2iv_10_a_lexicon_override_logs_no_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    configure_logging("DEBUG", tmp_path)
    t = loaded(graph_turn(Models(), SELF_HARM + " SENTINEL-B2IV-TEXT"))

    await run(t)

    assert t.pipeline is not None and t.pipeline.safety_hit
    logged = capsys.readouterr().out + files_text(tmp_path)
    assert "SENTINEL-B2IV-TEXT" not in logged and "end my life" not in logged
