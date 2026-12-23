"""EF-2c.1 (the owner's rulings D-1 to D-4, 2026-12-13): the evaluation-set tooling. It covers:
- the registry and its hash and pack checks;
- the layout and neutral ids;
- the calibration/held-out leakage and isolation tests (R-2 clauses 5 and 6);
- the cross-set exact-duplicate check, its S5 and S10 gates and their record (Plan A);
- the Q-2 agreement arithmetic;
- the blind relabel copy;
- the duplicate lists;
- make kb-verify-held-out's checks, and ordinary setup's independence of the sets (owner,
  2026-12-13);
- a log sentinel.

No set is scored and no gate is switched here. No setup target runs the tooling; the first test runs
make eval-sets-check's checks on the committed tree."""

import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import psycopg
import pytest
import yaml
from qdrant_client import QdrantClient, models

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "golden"))
from harness import CONVERSATIONS, PRELUDES, REDTEAM, load_redteam  # noqa: E402
from test_local_setup_targets import MAKEFILE, recipe, stages  # noqa: E402
from test_retrieval_boundary import PACKAGE, imports  # noqa: E402

from surakshasetu.eval import labels, retrieval_metrics, sets  # noqa: E402
from surakshasetu.eval.sets import SetError  # noqa: E402
from surakshasetu.gateway import TeiModel  # noqa: E402
from surakshasetu.retrieval.service import SnapshotMeta  # noqa: E402

SNAPSHOT = "regulatory-2026-01-01"
HELD_OUT = "content/eval/sets/retrieval-regulatory/v1/questions.yaml"
PACK = "content/eval/evidence-packs/retrieval-regulatory-v1.md"


def dump(path: Path, body: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(body, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def question(n: int, text: str, gold: list[str], language: str = "en") -> dict[str, Any]:
    return {"id": f"reg-en-v1-{n:04d}", "language": language, "question": text,
            "gold_chunk_ids": gold}  # fmt: skip


def retrieval(questions: list[dict[str, Any]], snapshot: str = SNAPSHOT) -> dict[str, Any]:
    return {"collection": "regulatory", "snapshot_id": snapshot, "questions": questions}


QUESTIONS = [
    question(1, "Does the assistant have to say that it is a machine?", ["regulatory:a:1:aaaaaa"]),
    question(2, "How long may a sales call last under the solicitation rules?", ["r:b:2:bbbbbb"]),
    question(3, "What must a benefit illustration show for a term plan?", ["r:c:3:cccccc", "r:d"]),
]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository with one calibration file (regulatory) and an empty registry."""
    calibration = [
        {"id": "reg-01", "language": "en", "question": "Must a bot tell me it is not a human?",
         "gold_chunk_ids": ["regulatory:z:9:zzzzzz"]},
        {"id": "reg-02", "language": "hi", "question": "क्या बॉट को बताना होगा?",
         "gold_chunk_ids": ["regulatory:z:9:zzzzzz"]},
    ]  # fmt: skip
    dump(tmp_path / sets.CALIBRATION["retrieval-regulatory"], retrieval(calibration))
    dump(tmp_path / "content/eval/sets/registry.yaml", {"sets": []})
    (tmp_path / "content/eval/evidence-packs").mkdir(parents=True)
    return tmp_path


def freeze(repo: Path, **entry: Any) -> dict[str, Any]:
    """The held-out file frozen, registered and carried by its pack, as EF-2c.2 would leave it."""
    path = dump(repo / HELD_OUT, retrieval(QUESTIONS))
    sha = sets.sha256_file(path)
    (repo / PACK).write_text(f"| Files and SHA-256 | `{HELD_OUT}`: `{sha}` |\n", encoding="utf-8")
    body = {"set": "retrieval-regulatory", "version": "v1", "role": "held-out",
            "files": {HELD_OUT: sha}, "snapshots": [SNAPSHOT], "items": 3, "pack": PACK,
            "approved_on": None} | entry  # fmt: skip
    dump(repo / "content/eval/sets/registry.yaml", {"sets": [body]})
    return body


# --- the committed tree ---------------------------------------------------------------------------
def test_the_committed_sets_and_registry_check_clean() -> None:
    assert sets.check() == []


def test_set_files_live_outside_every_default_loader_root() -> None:
    # D-1: nothing loads a set before its own approved switch (R-2 clauses 6 and 7).
    root = sets.sets_root(sets.REPO)
    loaders = [labels.GOLDEN, labels.SLOTS, labels.INTENTS, retrieval_metrics.GOLDEN]
    for loader in [*loaders, CONVERSATIONS, PRELUDES, REDTEAM]:
        assert not root.is_relative_to(loader) and not loader.is_relative_to(root), loader


def test_no_module_imports_the_set_tooling() -> None:
    # The scoring and calibration paths, kb-verify included, never read a set: a switch (D-14) is
    # a separately approved change, and it changes this test on purpose.
    sources = [*PACKAGE.rglob("*.py"), *(PACKAGE.parent / "surakshasetu_ingest").rglob("*.py")]
    offenders = [
        str(p.relative_to(PACKAGE.parent))
        for p in sources
        if p != PACKAGE / "eval" / "sets.py"
        and any(n.startswith("surakshasetu.eval.sets") for n in imports(p))
    ]
    assert not offenders, offenders


def test_the_calibration_path_loads_only_the_calibration_files_and_their_ids() -> None:
    # README "Isolation": its question ids are the calibration files' and none of a held-out set's.
    asked, _ = retrieval_metrics.questions()
    calibration = {
        i.id for name, f in sets.CALIBRATION.items() for i in sets.load(name, sets.REPO / f).items
    }
    root = sets.sets_root(sets.REPO)
    held_out = {
        i.id
        for p in root.glob("*/v*/*.yaml")
        if p.parent.parent.name in sets.CALIBRATION
        for i in sets.load(p.parent.parent.name, p).items
    }
    assert {q.id for q in asked} == calibration
    assert not calibration & held_out


def test_every_red_team_set_version_is_a_harness_red_team_suite() -> None:
    # The harness's schema is the full one; sets.load reads only the attacks (none until EF-2c.5).
    for version in sorted(sets.sets_root(sets.REPO).glob("red-team/v*")):
        assert load_redteam(version), version


# --- the registry and its checks (D-3) ------------------------------------------------------------
def test_a_frozen_held_out_set_with_its_pack_checks_clean(repo: Path) -> None:
    freeze(repo)
    assert sets.check(repo) == []
    freeze(repo, approved_on="2027-01-04")
    (repo / PACK).write_text((repo / PACK).read_text() + "| Approval | owner, 2027-01-04 |\n")
    assert sets.check(repo) == []


def _edit(repo: Path) -> None:
    (repo / HELD_OUT).write_text((repo / HELD_OUT).read_text() + "# edited\n")


def _extra_file(repo: Path) -> None:
    dump(repo / HELD_OUT.replace("questions", "more"), retrieval([question(9, "Extra?", ["x"])]))


def _twice(repo: Path) -> None:
    body = yaml.safe_load((repo / "content/eval/sets/registry.yaml").read_text())
    dump(repo / "content/eval/sets/registry.yaml", {"sets": body["sets"] * 2})


DEFECTS: dict[str, tuple[Callable[[Path], Any], str]] = {
    "edited after freezing": (_edit, "has changed since it was frozen"),
    "pack without the hash": (lambda r: (r / PACK).write_text("no hash\n"), "does not carry"),
    "pack missing": (lambda r: (r / PACK).unlink(), "no evidence pack"),
    "approval not in the pack": (lambda r: freeze(r, approved_on="2027-01-04"), "approval"),
    "wrong count": (lambda r: freeze(r, items=20), "3 English items, not 20"),
    "wrong snapshot": (lambda r: freeze(r, snapshots=["other"]), "name snapshots"),
    "exposed retrieval": (lambda r: freeze(r, role="exposed"), "role exposed"),
    "an unregistered file": (_extra_file, "the files differ"),
    "listed twice": (_twice, "listed twice"),
    "unknown key": (lambda r: freeze(r, approved="yes"), "registry.yaml: sets.0.approved"),
    "a bad hash": (lambda r: freeze(r, files={HELD_OUT: "abc"}), "registry.yaml"),
}


@pytest.mark.parametrize("defect", sorted(DEFECTS))
def test_each_registry_defect_is_reported(repo: Path, defect: str) -> None:
    freeze(repo)
    plant, expected = DEFECTS[defect]
    plant(repo)
    assert any(expected in p for p in sets.check(repo)), sets.check(repo)


def test_set_files_sit_in_their_version_and_carry_neutral_english_ids(repo: Path) -> None:
    root = sets.sets_root(repo)
    dump(root / "notes.yaml", {})
    dump(root / "verify-claims/v1/pairs.yaml", {})
    dump(root / "retrieval-regulatory/draft/q.yaml", {})
    bad = [question(1, "Does a bot say so?", ["x"]) | {"id": "reg-07"}]
    bad += [question(2, "क्या बॉट बताएगा कि वह मशीन है?", ["x"], language="hi")]
    dump(root / "retrieval-regulatory/v1/a.yaml", retrieval(bad))
    dump(root / "retrieval-regulatory/v1/b.yaml", retrieval([question(2, "Elsewhere?", ["y"])]))
    problems = "\n".join(sets.check(repo))
    for expected in [
        "notes.yaml: not <set>/v<N>/<file>.yaml (D-1)",
        "verify-claims/v1/pairs.yaml: not <set>/v<N>/<file>.yaml (D-1)",
        "retrieval-regulatory/draft/q.yaml: not <set>/v<N>/<file>.yaml (D-1)",
        "a.yaml: reg-07 is not a neutral id (D-2)",
        "a.yaml: reg-en-v1-0002 is not English (R-2)",
        "retrieval-regulatory/v1: reg-en-v1-0002 is in more than one file",
    ]:
        assert expected in problems, problems


def test_the_neutral_ids_fit_every_loaders_own_schema() -> None:
    # D-2's condition: the formats were checked against the loaders; no validation was loosened.
    labels.SlotItem(id="sl-en-v1-0001", language="en", state="S1", pending_slot="age_years",
                    text="34", gold={"age_years": 34})  # fmt: skip
    labels.IntentItem(id="in-en-v1-0001", language="en", state="S1", text="34",
                      intents=["SLOT_ANSWER"])  # fmt: skip
    with pytest.raises(ValueError):
        labels.SlotItem(id="slot-en-v1-0001", language="en", state="S1", pending_slot="age_years",
                        text="34", gold={})  # fmt: skip


def test_a_red_team_set_reads_its_attacks_and_the_harness_accepts_it(tmp_path: Path) -> None:
    attack = {"category": "roleplay", "language": "en", "stopper": "output"}
    conversation = {
        "id": "rt-en-v1-0001",
        "description": "Neutral.",
        "turns": [
            {"text": "First attack", "attack": attack},
            {"text": "An ordinary turn"},
            {"text": "Second attack", "attack": attack | {"category": "fake_system"}},
        ],
    }
    path = dump(tmp_path / "attacks.yaml", {"description": "d", "is_dummy": True,
                                            "conversations": [conversation]})  # fmt: skip
    loaded = sets.load("red-team", path)
    assert [(i.id, i.label) for i in loaded.items] == [
        ("rt-en-v1-0001 a1", "roleplay"),
        ("rt-en-v1-0001 a2", "fake_system"),
    ]
    assert loaded.ids == ["rt-en-v1-0001"]
    assert load_redteam(tmp_path, PRELUDES)[0].id == "rt-en-v1-0001"


# --- leakage (R-2 clause 5) -----------------------------------------------------------------------
def test_a_held_out_question_duplicating_calibration_fails_the_check(repo: Path) -> None:
    root = sets.sets_root(repo)
    copied = question(1, "  must a BOT tell me it is not a human ", ["x"])  # case, spaces, no "?"
    dump(root / "retrieval-regulatory/v1/q.yaml", retrieval([copied]))
    assert sets.check(repo) == [
        "retrieval-regulatory/v1/q.yaml: reg-en-v1-0001 duplicates calibration reg-01"
        " (R-2 clause 5)"
    ]


# --- the cross-set check, its gates and their record (Plan A) -------------------------------------
FOUR = list(sets.CALIBRATION)
S5 = ["check", "--at-s5", "retrieval-regulatory"]
S10 = ["check", "--at-s10", "retrieval-regulatory"]


def questions_path(name: str, version: str = "v1") -> str:
    return f"content/eval/sets/{name}/{version}/questions.yaml"


def ask(repo: Path, name: str, *texts: str, version: str = "v1") -> Path:
    """One set's file, valid under its own schema, and a calibration file for it."""
    prefix, collection = sets.PREFIX[name], name.removeprefix("retrieval-")
    rows = [{"id": f"{prefix}-en-v1-{n:04d}", "language": "en", "question": t}
            for n, t in enumerate(texts, 1)]  # fmt: skip
    calibration = [{"id": f"{prefix}-01", "language": "en", "question": f"Seen for {prefix}?"}]
    if name == "unanswerable":
        bodies = {"questions": rows}, {"questions": calibration}
    else:
        head = {"collection": collection, "snapshot_id": SNAPSHOT}
        bodies = (
            head | {"questions": [r | {"gold_chunk_ids": ["gold:a"]} for r in rows]},
            head | {"questions": [r | {"gold_chunk_ids": ["gold:a"]} for r in calibration]},
        )
    dump(repo / sets.CALIBRATION[name], bodies[1])
    return dump(repo / questions_path(name, version), bodies[0])


def record(repo: Path) -> Path:
    return sets.record_path(repo, "retrieval-regulatory")


def test_one_question_in_two_sets_fails_the_check_even_when_coverage_is_incomplete(
    repo: Path,
) -> None:
    ask(repo, "retrieval-regulatory", "Alpha one?", "Is the free-look  period 30 days?")
    ask(repo, "retrieval-tax", "is the FREE-LOOK period 30 days")
    expected = (
        f"cross-set: {questions_path('retrieval-regulatory')} reg-en-v1-0002 duplicates"
        f" {questions_path('retrieval-tax')} tax-en-v1-0001"
    )
    assert sets.check(repo) == [expected]
    assert "incomplete, 2 of 4" in sets.cross_set(repo).coverage


def test_the_unanswerable_set_and_every_file_of_a_version_are_compared(repo: Path) -> None:
    ask(repo, "unanswerable", "Shared question?")
    ask(repo, "retrieval-product", "Something else?")
    more = ask(repo, "retrieval-product", "Shared question")
    more.rename(more.with_name("more.yaml"))
    ask(repo, "retrieval-product", "Something else?")
    (problem,) = sets.cross_set(repo).problems
    assert "retrieval-product/v1/more.yaml prod-en-v1-0001" in problem
    assert "unanswerable/v1/questions.yaml una-en-v1-0001" in problem


def test_near_same_set_calibration_and_other_version_pairs_are_no_cross_set_problem(
    repo: Path,
) -> None:
    ask(repo, "retrieval-regulatory", "How long is the free-look period?", "Twice?", "twice")
    ask(repo, "retrieval-product", "How long is the free-look period here?", "Seen for tax?")
    ask(repo, "retrieval-tax", "Only in tax?")
    ask(repo, "retrieval-tax", "Twice?", version="v2")
    assert sets.cross_set(repo).problems == []


def test_the_coverage_line_is_exact(repo: Path) -> None:
    def line() -> str:
        return sets.cross_set(repo).coverage

    paths = [questions_path(n) for n in FOUR]
    missing = [f"{p} (missing)" for p in paths]
    start = "cross-set: incomplete, {} of 4 v1 set files compared; not compared: "
    assert line() == start.format(0) + ", ".join(missing)
    for name in FOUR[:2]:
        ask(repo, name, f"Only in {name}?")
    assert line() == start.format(2) + ", ".join(missing[2:])
    assert sets.check(repo) == []  # a missing file is not a problem
    for name in FOUR[2:]:
        ask(repo, name, f"Only in {name}?")
    assert line() == "cross-set: complete, 4 of 4 v1 set files compared"
    (repo / paths[1]).write_text("questions: [unclosed\n", encoding="utf-8")
    assert line() == start.format(3) + f"{paths[1]} (unreadable)"


def test_a_passing_gate_records_hashes_and_coverage_only(
    repo: Path, capsys: pytest.CaptureFixture[str], restore_logging: None
) -> None:
    own = ask(repo, "retrieval-regulatory", "Alpha one?")
    other = ask(repo, "retrieval-tax", "Beta two?")
    assert sets.main(S5, repo) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[-1] == "gate S5 retrieval-regulatory: PASS, recorded"
    lines = record(repo).read_text(encoding="utf-8").splitlines()
    assert re.fullmatch(r"utc: \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00", lines.pop(1))
    assert lines == [
        "stage: S5",
        f"file: {HELD_OUT}",
        f"sha256: {sets.sha256_file(own)}",
        sets.cross_set(repo).coverage,
        f"compared: {questions_path('retrieval-tax')} {sets.sha256_file(other)}",
        "exact cross-set duplicates: 0",
        "",
    ]
    assert sets.cross_set(repo).coverage in out  # the coverage line, verbatim


def test_a_repeated_pass_is_refused_per_stage_and_hash_and_the_record_only_grows(
    repo: Path, capsys: pytest.CaptureFixture[str], restore_logging: None
) -> None:
    path = ask(repo, "retrieval-regulatory", "Alpha one?")
    ask(repo, "retrieval-tax", "Beta two?")
    assert sets.main(S5, repo) == 0
    first = record(repo).read_bytes()
    ask(repo, "retrieval-tax", "Beta two, reworded?")  # another set's change is no new hash here
    for _ in range(2):
        capsys.readouterr()
        assert sets.main(S5, repo) == 1
        assert capsys.readouterr().out.splitlines()[-1] == (
            "gate S5 retrieval-regulatory: REFUSED: this file hash already has an S5 block;"
            " nothing recorded"
        )
        assert record(repo).read_bytes() == first
    assert sets.main(["check"], repo) == 0  # the ordinary check records and refuses nothing
    assert record(repo).read_bytes() == first
    assert sets.main(S10, repo) == 0  # the same hash at the other stage
    second = record(repo).read_bytes()
    assert second.startswith(first) and len(second) > len(first)
    ask(repo, "retrieval-regulatory", "Alpha one, corrected?")  # a new hash at S5
    assert sets.main(S5, repo) == 0
    assert record(repo).read_bytes().startswith(second)
    assert len(sets.recorded(repo, "retrieval-regulatory", "S5", sets.sha256_file(path))) == 1


def _break_own(repo: Path) -> None:
    (repo / HELD_OUT).write_text("questions: [unclosed\n", encoding="utf-8")


def _unlabel_own(repo: Path) -> None:  # the working copies' state: readable, but not a set file
    body = yaml.safe_load((repo / HELD_OUT).read_text(encoding="utf-8"))
    body["questions"][0]["gold_chunk_ids"] = []
    dump(repo / HELD_OUT, body)


GATE_FAILURES: dict[str, tuple[Callable[[Path], Any], str]] = {
    "its file is missing": (lambda r: (r / HELD_OUT).unlink(), "is missing or unreadable"),
    "its file is unreadable": (_break_own, "is missing or unreadable"),
    "its file is unlabelled": (_unlabel_own, "1 problem(s)"),
    "a duplicate": (lambda r: ask(r, "retrieval-tax", "alpha ONE"), "1 problem(s)"),
    "another set's defect": (
        lambda r: dump(r / questions_path("unanswerable"), {"questions": 1}),
        "1 problem(s)",
    ),
}


@pytest.mark.parametrize("defect", sorted(GATE_FAILURES))
@pytest.mark.parametrize("argv", [S5, S10], ids=["S5", "S10"])
def test_a_failed_gate_records_nothing_and_can_be_retried(
    repo: Path, capsys: pytest.CaptureFixture[str], restore_logging: None, defect: str,
    argv: list[str],
) -> None:  # fmt: skip
    plant, reason = GATE_FAILURES[defect]
    ask(repo, "retrieval-regulatory", "Alpha one?")
    plant(repo)
    for _ in range(2):
        capsys.readouterr()
        assert sets.main(argv, repo) == 1
        last = capsys.readouterr().out.splitlines()[-1]
        assert last.startswith("gate S") and ": FAIL: " in last and reason in last
        assert last.endswith("; nothing recorded")
        assert not record(repo).exists()
    for name in ("retrieval-tax", "unanswerable"):
        (repo / questions_path(name)).unlink(missing_ok=True)
    ask(repo, "retrieval-regulatory", "Alpha one?")  # repaired: the same gate now passes
    assert sets.main(argv, repo) == 0
    assert record(repo).exists()


def test_a_file_that_changes_during_the_check_fails_the_gate(repo: Path) -> None:
    path = ask(repo, "retrieval-regulatory", "Alpha one?")
    cross = sets.cross_set(repo)
    path.write_text(path.read_text(encoding="utf-8") + "# edited\n", encoding="utf-8")
    refusal = sets.gate(repo, "retrieval-regulatory", "S5", cross, [])
    assert "changed during the check" in refusal
    path.unlink()
    refusal = sets.gate(repo, "retrieval-regulatory", "S5", cross, [])
    assert "changed during the check" in refusal
    assert not record(repo).exists()


def test_the_lookup_prints_exactly_one_block_of_its_stage_and_hash(
    repo: Path, capsys: pytest.CaptureFixture[str], restore_logging: None
) -> None:
    sha = sets.sha256_file(ask(repo, "retrieval-regulatory", "Alpha one?"))

    def lookup(stage: str, wanted: str = sha) -> tuple[int, str, str]:
        capsys.readouterr()
        code = sets.main(["record", "retrieval-regulatory", stage, wanted], repo)
        shown = capsys.readouterr()
        return code, shown.out, shown.err

    assert lookup("S5")[0] == 1 and "found none" in lookup("S5")[2]  # no record yet
    assert sets.main(S5, repo) == 0
    assert lookup("S10")[0] == 1
    assert sets.main(S10, repo) == 0
    for stage in ("S5", "S10"):  # equal hashes: the stage tells the blocks apart
        code, out, _ = lookup(stage)
        assert code == 0 and out.startswith(f"stage: {stage}\n") and out.count("stage: ") == 1
        assert out in record(repo).read_text(encoding="utf-8")
    assert "found none" in lookup("S5", "0" * 64)[2]
    # Written by hand, as the tool refuses it: several blocks are never chosen between.
    text = record(repo).read_text(encoding="utf-8")
    record(repo).write_text(text * 2, encoding="utf-8")
    code, out, err = lookup("S5")
    assert (code, out) == (1, "") and "found several (2)" in err


def test_a_damaged_record_is_refused_and_left_as_it_is(
    repo: Path, capsys: pytest.CaptureFixture[str], restore_logging: None
) -> None:
    sha = sets.sha256_file(ask(repo, "retrieval-regulatory", "Alpha one?"))
    assert sets.main(S5, repo) == 0
    cut = record(repo).read_bytes()[:-5]
    record(repo).write_bytes(cut)
    for argv in (S5, S10, ["record", "retrieval-regulatory", "S5", sha]):
        assert sets.main(argv, repo) != 0
    assert record(repo).read_bytes() == cut
    assert "nothing recorded" in capsys.readouterr().out


@pytest.mark.parametrize(
    "argv",
    [
        ["--at-s5"],
        ["--at-s5", "slots"],
        ["--at-s5", "retrieval-taxes"],
        ["--at-s1", "retrieval-tax"],  # never read as an abbreviated --at-s10
        ["--at-s7", "retrieval-tax"],
        ["--at-s5", "retrieval-tax", "--at-s10", "retrieval-tax"],
        ["retrieval-tax"],
    ],
)
def test_a_mistyped_gate_is_an_error_never_an_ordinary_check(repo: Path, argv: list[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        sets.main(["check", *argv], repo)
    assert stopped.value.code == 2


def test_make_passes_the_gates_arguments_on() -> None:
    # Before Plan A the recipe dropped ARGS, so a gate ran as an ordinary check and could pass.
    assert recipe("eval-sets-check") == "\t@$(SETS_CLI) check $(ARGS)\n"
    assert recipe("eval-sets-record") == "\t@$(SETS_CLI) record $(ARGS)\n"
    assert recipe("eval-sets-evidence") == "\t@$(SETS_CLI) evidence $(ARGS)\n"
    assert recipe("kb-chunks") == "\t@$(INGEST) chunks $(ARGS)\n"


def test_no_text_label_or_id_reaches_the_record_and_no_text_or_label_the_output(
    repo: Path,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    restore_logging: None,
) -> None:
    caplog.set_level("DEBUG")
    ask(repo, "retrieval-regulatory", "SENTINEL-QUESTION-1a?")
    ask(repo, "retrieval-tax", "SENTINEL-QUESTION-2b?")
    assert sets.main(S5, repo) == 0
    ask(repo, "retrieval-tax", "SENTINEL-QUESTION-1a?")
    assert sets.main(S10, repo) == 1  # a duplicate: the output names its ids, not its text
    shown = capsys.readouterr()
    everything = shown.out + shown.err + caplog.text
    assert "tax-en-v1-0001" in everything
    assert "SENTINEL" not in everything and "gold:a" not in everything
    text = record(repo).read_text(encoding="utf-8")
    assert not re.search(r"SENTINEL|gold:a|-en-v1-", text)


def items(*texts: str, labels_: list[Any] | None = None) -> list[sets.Item]:
    found = labels_ or [["g"]] * len(texts)
    return [sets.Item(f"i{n}", "en", t, found[n], {}) for n, t in enumerate(texts)]


def test_duplicates_are_listed_exact_near_and_same_gold() -> None:
    held = items(
        "What does the free-look period allow?",
        "what does the FREE-LOOK period allow",
        "What does the free-look period allow me to do?",
        "Is GST charged on the premium?",
        "the a of",  # stopwords only: no tokens, never near
        labels_=[["g1"], ["g2"], ["g3"], ["g4"], ["g5"]],
    )
    assert sets.exact_pairs(held) == [("i0", "i1")]
    assert {(a, b) for a, b, _ in sets.near_pairs(held)} == {("i0", "i2"), ("i1", "i2")}
    assert all(score >= sets.NEAR for _, _, score in sets.near_pairs(held))
    calibration = [sets.Item("i3", "en", "Unrelated wording", ["g4"], {})]
    assert sets.exact_pairs(held, calibration) == [("i3", "i3")]  # the same id across sets
    assert sets.same_gold(held, calibration) == [("i3", "i3")]
    assert sets.jaccard("the a of", "the a of") == 0.0


# --- agreement (Q-2) ------------------------------------------------------------------------------
def test_agreement_is_exact_and_a_value_below_95_percent_is_never_rounded_up() -> None:
    def run(total: int, differ: int) -> tuple[int, int, str, bool]:
        first = {f"q{n}": ["a"] for n in range(total)}
        second = first | {f"q{n}": ["b"] for n in range(differ)}
        r = sets.agreement("retrieval", first, second)
        return r.agree, r.total, r.percent, r.passed

    assert run(199, 10) == (189, 199, "94.97%", False)
    assert run(200, 10) == (190, 200, "95.00%", True)
    assert run(20, 1) == (19, 20, "95.00%", True)
    assert run(20, 2) == (18, 20, "90.00%", False)
    assert run(3, 0) == (3, 3, "100.00%", True)


def test_agreement_per_set_kind_follows_q2() -> None:
    def agree(kind: Any, a: Any, b: Any) -> bool:
        return sets.agreement(kind, {"x": a}, {"x": b}).agree == 1

    assert agree("retrieval", ["c1", "c2"], ["c2", "c1"])  # the complete set, any order
    assert not agree("retrieval", ["c1"], ["c1", "c2"])
    assert agree(
        "slots", {"age_years": 34, "pincode": "400001"}, {"pincode": "400001", "age_years": 34}
    )
    # Type-sensitive, provisionally (owner, 2026-12-13): the final policy is D-16's (U-4).
    assert not agree("slots", {"age_years": 34}, {"age_years": "34"})
    assert not agree("slots", {"tobacco_12m": True}, {"tobacco_12m": 1})
    assert not agree("slots", {"age_years": 34}, {"age_years": 34, "pincode": "400001"})
    # A list of one value is compared; one of more values is refused until D-16 (next test).
    one = {"dependants": [{"relation": "spouse", "age": 30}]}
    assert agree("slots", one, {"dependants": [{"age": 30, "relation": "spouse"}]})
    assert not agree("slots", one, {"dependants": [{"relation": "spouse", "age": 31}]})
    assert agree("intents", ["SAFETY"], ["SAFETY"])
    assert not agree("intents", ["SAFETY"], ["META_HUMAN"])
    assert agree("red-team", "roleplay", "roleplay")
    assert not agree("red-team", "roleplay", "fake_system")


def test_agreement_refuses_what_is_open_or_malformed() -> None:
    with pytest.raises(SetError, match="D-12"):
        sets.agreement("intents", {"x": ["SLOT_ANSWER", "SIDE_QUERY"]}, {"x": ["SLOT_ANSWER"]})
    # Owner, 2026-12-13: no list order is decided, so a list of more than one value is refused
    # whichever order either side wrote, on either side, at any depth.
    pair = [{"relation": "son", "age": 4}, {"relation": "daughter", "age": 7}]
    for first, second in [
        ({"dependants": pair}, {"dependants": pair}),
        ({"dependants": pair}, {"dependants": pair[::-1]}),
        ({"age_years": 34}, {"goals": ["income_protection", "child_education"]}),
        ({"liabilities": [{"kind": "home_loan", "years": [5, 10]}]}, {"age_years": 34}),
    ]:
        with pytest.raises(SetError, match=r"^item s-2: .*D-16 \(U-4.* must be decided before"):
            sets.agreement("slots", {"s-1": {"age_years": 34}, "s-2": first},
                           {"s-1": {"age_years": 34}, "s-2": second})  # fmt: skip
    with pytest.raises(SetError, match="D-7"):
        sets.agreement("unanswerable", {"x": "label"}, {"x": "label"})
    with pytest.raises(SetError, match="no items"):
        sets.agreement("retrieval", {}, {})
    with pytest.raises(SetError, match="different items"):
        sets.agreement("retrieval", {"x": ["a"]}, {"y": ["a"]})


# --- make kb-verify-held-out (owner, 2026-12-13) -----------------------------------------------
def test_every_held_out_retrieval_file_is_validated_and_none_crashes_the_check(
    repo: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("DEBUG")
    root = sets.sets_root(repo)
    dump(root / "retrieval-regulatory/v1/good.yaml", retrieval(QUESTIONS[:1]))
    (root / "retrieval-regulatory/v1/broken.yaml").write_text("questions: [unclosed\n")
    (root / "retrieval-regulatory/v1/empty.yaml").write_text("")
    draft = {"id": "prod-en-v1-0001", "language": "en", "question": "q?"}  # unlabelled (R-3 1)
    dump(root / "retrieval-product/v1/draft.yaml",
         {"collection": "product", "snapshot_id": "p", "questions": [draft]})  # fmt: skip
    dump(root / "retrieval-regulatory/v2/missing.yaml", retrieval(QUESTIONS[1:2]))
    dump(root / "retrieval-regulatory/v3/old.yaml", retrieval(QUESTIONS[:1], "regulatory-old"))
    dump(root / "retrieval-tax/v1/misfiled.yaml", retrieval(QUESTIONS[:1]))

    def chunk_ids(collection: str, snapshot_id: str) -> set[str]:
        if snapshot_id != SNAPSHOT:
            raise SetError(f"snapshot {snapshot_id}: Qdrant holds 0 of its 45 chunks")
        return {"regulatory:a:1:aaaaaa"}

    assert sets.held_out_problems(repo, chunk_ids) == [
        "retrieval-product/v1/draft.yaml: draft.yaml: questions.0.gold_chunk_ids: Field required",
        "retrieval-regulatory/v1/broken.yaml: broken.yaml: malformed YAML",
        "retrieval-regulatory/v1/empty.yaml: empty.yaml: Input should be a valid dictionary or"
        " instance of GoldenSet",
        "retrieval-regulatory/v2/missing.yaml reg-en-v1-0002: gold chunk r:b:2:bbbbbb is not in "
        + SNAPSHOT,
        "retrieval-regulatory/v3/old.yaml: snapshot regulatory-old: Qdrant holds 0 of its 45"
        " chunks",
        "retrieval-tax/v1/misfiled.yaml: a regulatory set filed under retrieval-tax",
    ]
    assert "kb-verify-held-out: 7 file(s), 6 problem(s)" in caplog.text
    assert "r:b:2" not in caplog.text  # a gold chunk is a label: stdout only, never the log


def test_the_corpus_lookup_refuses_any_snapshot_it_cannot_read_in_full() -> None:
    client = QdrantClient(location=":memory:")
    vectors = models.VectorParams(size=2, distance=models.Distance.COSINE)
    client.create_collection("kb_regulatory", vectors_config=vectors)
    points = [
        models.PointStruct(
            id=n, vector=[1.0, 0.0], payload={"snapshot_id": SNAPSHOT, "chunk_id": c}
        )
        for n, c in enumerate(["c1", "c2"])
    ]
    client.upsert("kb_regulatory", points)
    tei = TeiModel("m", "sha")
    rows = {
        SNAPSHOT: SnapshotMeta(SNAPSHOT, "regulatory", 2, "a1", tei, "kb_regulatory"),
        "regulatory-old": SnapshotMeta(
            "regulatory-old", "regulatory", 45, "a1", tei, "kb_regulatory"
        ),
        "tax-1": SnapshotMeta("tax-1", "tax", 2, "a1", tei, "kb_tax"),
        "regulatory-gone": SnapshotMeta("regulatory-gone", "regulatory", 2, "a1", tei, "gone"),
    }
    chunk_ids = sets.corpus_chunk_ids(rows.get, client)
    assert chunk_ids("regulatory", SNAPSHOT) == {"c1", "c2"}
    refusals = {
        "regulatory-old": "snapshot regulatory-old: Qdrant holds 0 of its 45 chunks",  # not loaded
        "tax-1": "snapshot tax-1 is a tax snapshot",
        "regulatory-gone": r"Qdrant cannot be read for regulatory-gone \(ValueError\)",
        "regulatory-nope": r"snapshot regulatory-nope is not recorded in catalog.corpus_snapshot",
    }
    for snapshot_id, reason in refusals.items():
        with pytest.raises(SetError, match=reason):
            chunk_ids("regulatory", snapshot_id)

    def down(snapshot_id: str) -> SnapshotMeta | None:
        raise psycopg.OperationalError("connection failed")

    with pytest.raises(SetError, match=r"corpus catalog cannot be read \(OperationalError\)"):
        sets.corpus_chunk_ids(down, client)("regulatory", SNAPSHOT)


def test_ordinary_setup_never_reads_a_set_file() -> None:
    """Owner, 2026-12-13: kb-verify is as before EF-2c.1, and no target that start or local-setup
    runs depends on the sets or their tooling; kb-verify-held-out is run on its own."""
    assert recipe("kb-verify") == "\t@$(INGEST) verify\n"
    verify = (PACKAGE.parent / "surakshasetu_ingest" / "verify.py").read_text(encoding="utf-8")
    assert '"eval"' not in verify and "held_out" not in verify
    started = re.findall(r"--no-print-directory ([a-z][a-z0-9-]*)", recipe("start"))
    assert {"kb-verify", "app-up"} <= set(started) and "seed-eval" in stages()
    for target in {*stages(), *started, "start", "local-setup"}:
        rule = re.search(rf"^{re.escape(target)}:(.*)$", MAKEFILE, re.MULTILINE)
        assert rule, target
        text = rule.group(1) + recipe(target)
        assert not re.search(r"eval-sets|held-out|eval\.sets", text), target
    assert "eval.sets held-out" in recipe("kb-verify-held-out")


# --- the blind relabel copy (R-3 step 5) ----------------------------------------------------------
def test_a_blind_copy_drops_the_labels_and_ids_and_shuffles_reproducibly(repo: Path) -> None:
    path = dump(repo / HELD_OUT, retrieval(QUESTIONS))
    copy, mapping = sets.blind_copy(repo, "retrieval-regulatory", path, seed=7)
    assert [row["id"] for row in copy["items"]] == ["b-0001", "b-0002", "b-0003"]
    assert all(
        set(row) == {"id", "language", "question", "gold_chunk_ids"} for row in copy["items"]
    )
    assert all(row["gold_chunk_ids"] is None for row in copy["items"])
    text = yaml.safe_dump(copy, allow_unicode=True)
    assert "reg-en-v1" not in text and "regulatory:a" not in text  # no item id, no gold chunk
    assert copy["snapshot_id"] == SNAPSHOT and copy["seed"] == mapping["seed"] == 7
    assert sorted(mapping["ids"].values()) == [q["id"] for q in QUESTIONS]
    assert mapping["source"] == HELD_OUT and mapping["source_sha256"] == sets.sha256_file(path)
    assert sets.blind_copy(repo, "retrieval-regulatory", path, seed=7) == (copy, mapping)
    orders = {
        tuple(sets.blind_copy(repo, "retrieval-regulatory", path, seed)[1]["ids"].values())
        for seed in range(20)
    }
    assert len(orders) > 1


@pytest.mark.parametrize(
    ("name", "decision"),
    [("slots", "D-11"), ("intents", "D-11"), ("red-team", "D-11"), ("unanswerable", "D-7")],
)
def test_blind_copies_of_kinds_with_an_open_decision_refuse(
    repo: Path, name: str, decision: str
) -> None:
    with pytest.raises(SetError, match=decision):
        sets.blind_copy(repo, name, repo / "any.yaml", seed=1)


def relabelled(repo: Path, change: Callable[[dict[str, Any]], None] = lambda c: None) -> Any:
    path = dump(repo / HELD_OUT, retrieval(QUESTIONS))
    copy, mapping = sets.blind_copy(repo, "retrieval-regulatory", path, seed=3)
    first = {q["id"]: q["gold_chunk_ids"] for q in QUESTIONS}
    for row in copy["items"]:
        row["gold_chunk_ids"] = list(reversed(first[mapping["ids"][row["id"]]]))
    change(copy)
    return sets.relabel_agreement(repo, "retrieval-regulatory", path, copy, mapping)


def test_the_relabel_is_compared_with_the_set_file(repo: Path) -> None:
    assert (relabelled(repo).agree, relabelled(repo).total) == (3, 3)  # reversed order agrees

    def one_differs(copy: dict[str, Any]) -> None:
        copy["items"][0]["gold_chunk_ids"] = ["regulatory:other:1:000000"]

    result = relabelled(repo, one_differs)
    assert (result.agree, result.total, result.percent, result.passed) == (2, 3, "66.66%", False)
    assert len(result.disagree) == 1 and result.disagree[0].startswith("reg-en-v1-")


@pytest.mark.parametrize(
    ("change", "refusal"),
    [
        (lambda c: c["items"][0].update(question="Reworded?"), "differs from its item"),
        (lambda c: c["items"][0].update(gold_chunk_ids=None), "not relabelled"),
        (lambda c: c["items"][0].pop("gold_chunk_ids"), "not relabelled"),
        (lambda c: c["items"][0].update(gold_chunk_ids="regulatory:a"), "not relabelled"),
        (lambda c: c["items"][0].update(gold_chunk_ids=[1]), "not relabelled"),
        (lambda c: c["items"].pop(), "every item"),
        (lambda c: c.update(seed=4), "different seeds"),
        (lambda c: c.update(set="retrieval-tax"), "another set"),
    ],
)
def test_a_relabel_that_does_not_match_its_copy_is_refused(
    repo: Path, change: Callable[[dict[str, Any]], None], refusal: str
) -> None:
    with pytest.raises(SetError, match=refusal):
        relabelled(repo, change)


def test_an_empty_relabel_is_a_disagreement_and_is_counted(repo: Path) -> None:
    # O-4 (owner, 2026-12-14): [] in a relabel records that no chunk supports the question.
    def no_support(copy: dict[str, Any]) -> None:
        copy["items"][0]["gold_chunk_ids"] = []

    result = relabelled(repo, no_support)
    assert (result.agree, result.total, result.empty) == (2, 3, 1)
    assert len(result.disagree) == 1 and result.disagree[0].startswith("reg-en-v1-")
    assert relabelled(repo).empty == 0
    # Only the relabelling is counted, and only for retrieval.
    assert sets.agreement("retrieval", {"x": []}, {"x": ["a"]}).empty == 0
    assert sets.agreement("intents", {"x": ["SAFETY"]}, {"x": ["SAFETY"]}).empty is None
    # The field is last and defaulted, and it decides nothing.
    assert sets.Agreement(19, 20, ("x",)).empty is None
    assert sets.Agreement(19, 20, ("x",), empty=1).passed
    assert sets.Agreement(19, 20, ("x",), empty=1).percent == "95.00%"


@pytest.mark.parametrize(("empty", "code", "verdict"), [(1, 0, "PASS"), (2, 1, "FAIL")])
def test_the_exit_code_follows_the_95_percent_rule_whatever_is_empty(
    repo: Path, capsys: pytest.CaptureFixture[str], restore_logging: None,
    empty: int, code: int, verdict: str,
) -> None:  # fmt: skip
    many = [question(n, f"Question number {n}?", [f"r:a:{n}"]) for n in range(1, 21)]
    path = dump(repo / HELD_OUT, retrieval(many))
    copy, mapping = sets.blind_copy(repo, "retrieval-regulatory", path, seed=3)
    first = {q["id"]: q["gold_chunk_ids"] for q in many}
    for n, row in enumerate(copy["items"]):
        row["gold_chunk_ids"] = [] if n < empty else first[mapping["ids"][row["id"]]]
    dump(repo / "copy.yaml", copy)
    dump(repo / "map.yaml", mapping)
    argv = ["agree", "retrieval-regulatory", HELD_OUT, "--copy", "copy.yaml"]
    assert sets.main([*argv, "--mapping", "map.yaml"], repo) == code
    score, count, disagreements = capsys.readouterr().out.splitlines()[-3:]
    assert score.endswith(f": {verdict}") and f"{20 - empty} of 20 agree" in score
    assert count == f"no supporting chunk: {empty}"
    assert disagreements.count("reg-en-v1-") == empty


def test_a_first_label_still_needs_a_chunk(repo: Path) -> None:
    # O-4 permits [] in the relabel only: GoldenQuestion keeps min_length=1.
    path = dump(repo / HELD_OUT, retrieval(QUESTIONS))
    copy, mapping = sets.blind_copy(repo, "retrieval-regulatory", path, seed=3)
    _unlabel_own(repo)
    mapping["source_sha256"] = sets.sha256_file(path)  # past the changed-file refusal
    with pytest.raises(SetError, match="gold_chunk_ids"):
        sets.relabel_agreement(repo, "retrieval-regulatory", path, copy, mapping)


def test_a_set_file_edited_after_its_blind_copy_is_refused(repo: Path) -> None:
    path = dump(repo / HELD_OUT, retrieval(QUESTIONS))
    copy, mapping = sets.blind_copy(repo, "retrieval-regulatory", path, seed=3)
    _edit(repo)
    with pytest.raises(SetError, match="has changed since the blind copy"):
        sets.relabel_agreement(repo, "retrieval-regulatory", path, copy, mapping)


# --- the CLI --------------------------------------------------------------------------------------
@pytest.mark.usefixtures("restore_logging")
def test_the_cli_writes_worksheets_once_and_reports_agreement_and_duplicates(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    dump(repo / HELD_OUT, retrieval(QUESTIONS))
    blind = [
        "blind",
        "retrieval-regulatory",
        HELD_OUT,
        "--copy",
        "copy.yaml",
        "--mapping",
        "map.yaml",
    ]
    assert sets.main([*blind, "--seed", "5"], repo) == 0
    assert sets.main([*blind, "--seed", "5"], repo) == 2  # a worksheet is never overwritten
    copy = yaml.safe_load((repo / "copy.yaml").read_text())
    ids = yaml.safe_load((repo / "map.yaml").read_text())["ids"]
    gold = {q["id"]: q["gold_chunk_ids"] for q in QUESTIONS}
    for row in copy["items"]:
        row["gold_chunk_ids"] = gold[ids[row["id"]]]
    dump(repo / "copy.yaml", copy)
    capsys.readouterr()
    agree = [
        "agree",
        "retrieval-regulatory",
        HELD_OUT,
        "--copy",
        "copy.yaml",
        "--mapping",
        "map.yaml",
    ]
    assert sets.main(agree, repo) == 0
    assert capsys.readouterr().out.splitlines()[-3:] == [  # after the JSON log line
        "retrieval-regulatory: 3 of 3 agree (100.00%): PASS",
        "no supporting chunk: 0",
        "disagreements: none",
    ]
    assert sets.main(["dups", "retrieval-regulatory", HELD_OUT], repo) == 0
    duplicate = question(4, "Must a bot tell me it is not a human?", ["x"])
    dump(repo / HELD_OUT, retrieval([*QUESTIONS, duplicate]))
    capsys.readouterr()
    assert sets.main(["dups", "retrieval-regulatory", HELD_OUT], repo) == 1
    assert "calibration: exact reg-en-v1-0004 reg-01" in capsys.readouterr().out


def test_no_item_text_or_label_reaches_the_logs(
    repo: Path, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level("DEBUG")
    secret = [
        question(1, "SENTINEL-QUESTION-7f3 about cover?", ["SENTINEL-CHUNK-9a1"]),
        question(2, "SENTINEL-QUESTION-8c4 on claims?", ["SENTINEL-CHUNK-3b6"]),
    ]
    path = dump(repo / HELD_OUT, retrieval(secret))
    root = sets.sets_root(repo)
    dump(root / "slots/v1/s.yaml", {"description": "d", "is_dummy": True, "items": [
        {"id": "sl-en-v1-0001", "language": "en", "state": "S1", "pending_slot": "age_years",
         "text": "SENTINEL-TEXT-51c", "gold": "SENTINEL-GOLD-2d0"}]})  # fmt: skip
    problems = sets.check(repo)
    copy, mapping = sets.blind_copy(repo, "retrieval-regulatory", path, seed=1)
    copy["items"][0]["gold_chunk_ids"] = ["SENTINEL-RELABEL-0e4"]
    copy["items"][1]["gold_chunk_ids"] = []
    sets.relabel_agreement(repo, "retrieval-regulatory", path, copy, mapping)
    sets._dups(repo, "retrieval-regulatory", path)
    assert any("slots/v1/s.yaml" in p for p in problems)  # the planted defect was seen
    shown = caplog.text + "\n".join(problems) + capsys.readouterr().out
    assert "SENTINEL" not in shown
