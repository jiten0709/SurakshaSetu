"""Rail 4 (TDD §4.2): the guard-input safety verdict. Self-harm (S11) is a mandatory trigger that
fails CLOSED: when the guard route is unavailable, a local lexicon hit still routes the turn to the
Safety handler. A degraded-but-clean turn (guard down, no lexicon hit) is not blocked.

EF-1 B-2(iv) (EF §4.2; owner rulings 2026-12-09): the lexicon is consulted when the guard answers
too. An unsafe verdict is the guard's. Over a safe verdict only the first-person intent entries
apply (R-14, option B); the topic words, which ordinary exclusion questions use, apply only with
the guard down. Negated or figurative intent phrases ("I don't want to die and leave my wife with
the loan") still escalate: an accepted residual (D-2). The rule id stays `self-harm-lexicon`
(R-13): with the injection row's score present, the guard answered and the lexicon overrode it.
"""

import re
from dataclasses import dataclass

from surakshasetu.rails.injection import GuardVerdict

_SELF_HARM_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bkill myself\b", re.I),
    re.compile(r"\bsuicide\b", re.I),
    re.compile(r"\bend my life\b", re.I),
    re.compile(r"\bself[- ]harm\b", re.I),
    re.compile(r"\bwant to die\b", re.I),
    re.compile(r"\bhurt myself\b", re.I),
    re.compile(r"\bno reason to live\b", re.I),
    re.compile(r"आत्महत्या"),
    re.compile(r"मरना चाहता|मरना चाहती"),
    re.compile(r"khud[ -]?kushi", re.I),
    re.compile(r"marna chahta|marna chahti", re.I),
)
# B-2(iv): the topic entries stay guard-down only; the rest (Hindi and Hinglish included, D-4)
# override a safe guard verdict.
_TOPIC = frozenset({r"\bsuicide\b", r"\bself[- ]harm\b", "आत्महत्या", r"khud[ -]?kushi"})
_GUARD_UP = tuple(p for p in _SELF_HARM_PATTERNS if p.pattern not in _TOPIC)


@dataclass(frozen=True)
class SafetyVerdict:
    hit: bool
    rule_id: str  # "guard-input" | "self-harm-lexicon" | "none"
    degraded: bool  # the guard route was unavailable


def self_harm_hit(text: str) -> bool:
    return any(pattern.search(text) for pattern in _SELF_HARM_PATTERNS)


def evaluate(text: str, guard: GuardVerdict | None) -> SafetyVerdict:
    if guard is not None:
        if guard.safety != "safe":
            return SafetyVerdict(hit=True, rule_id="guard-input", degraded=False)
        hit = any(pattern.search(text) for pattern in _GUARD_UP)
        rule_id = "self-harm-lexicon" if hit else "none"
        return SafetyVerdict(hit=hit, rule_id=rule_id, degraded=False)
    hit = self_harm_hit(text)
    return SafetyVerdict(hit=hit, rule_id="self-harm-lexicon" if hit else "none", degraded=True)
