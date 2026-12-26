"""EF-2c.2 Plan B (owner, 2026-12-26): the unanswerable set's schema, approval record, blind copy,
agreement, and its evidence and adjudication checks (content/eval/annotation/unanswerable/
tooling-plan.md, "§" below). Every id, document, chunk text and question here is invented.

A pass is mechanical. No test here, and nothing the tool prints, says that a label is correct."""

import copy
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from surakshasetu.eval import sets, una_evidence
from surakshasetu.eval.sets import SetError
from surakshasetu.kb.golden import HeldOutUnanswerableSet
from surakshasetu.kb.manifest import check_snapshot_prefix
from surakshasetu.kb.payload import COLLECTIONS, chunk_id, content_sha256

NAME = "unanswerable"
IDS = {c: f"{c}-2026-01-01" for c in COLLECTIONS}
SET_FILE = f"content/eval/sets/{NAME}/v1/questions.yaml"
ANN = f"content/eval/annotation/{NAME}/v1"
REGISTRY = "content/eval/sets/registry.yaml"
PACK = "content/eval/evidence-packs/unanswerable-v1.md"
TAIL = "(mechanical checks only; not proof that any label is correct)"
# doc id -> (collection, chunk text, a quote from it)
CORPUS = {
    "SENTINEL-DOC:a": ("regulatory", "SENTINEL-TEXT-1 a call may last\n\nten minutes.",
                       "may last ten minutes"),
    "SENTINEL-DOC:b": ("regulatory", "SENTINEL-TEXT-2 a bot says it is one.", "a bot says"),
    "SENTINEL-DOC:c": ("product", "SENTINEL-TEXT-3 the grace period is a month.", "grace period"),
    "SENTINEL-DOC:d": ("tax", "SENTINEL-TEXT-4 the limit is two lakh.", "limit is two lakh"),
}  # fmt: skip
DOCS = list(CORPUS)
CHUNK = {
    doc: chunk_id(collection, doc, "1", content_sha256(text))  # type: ignore[arg-type]
    for doc, (collection, text, _) in CORPUS.items()
}
A, B, C, D = DOCS
Change = Callable[["World"], Any]


def item(n: int) -> str:
    return f"una-en-v1-{n:04d}"


def blind(n: int) -> str:
    return f"b-{41 - n:04d}"  # any order but the set's


def asked(n: int) -> str:
    return f"SENTINEL-QUESTION-{n} about the rules?"


def cite(doc: str) -> dict[str, Any]:
    return {"chunk_id": CHUNK[doc], "rule": "UNA-P2", "quotes": [CORPUS[doc][2]]}


def documents(supports: str = "", undecided: str = "") -> dict[str, Any]:
    """A pass's decisions. Each argument is one document, or none."""
    out: dict[str, Any] = {doc: {"decision": "no_support"} for doc in DOCS}
    if supports:
        out[supports] = {"decision": "supports", "chunks": [cite(supports)]}
    if undecided:
        out[undecided] = {"decision": "undecided", "why": "SENTINEL-REASON unclear",
                          "chunks": [cite(undecided)]}  # fmt: skip
    return out


def ruled(ruling: str, *listed: str, on: str = A) -> dict[str, Any]:
    """One adjudicator's ruling: `on` decides it, and every other `listed` chunk is no_support."""
    out: dict[str, Any] = {
        doc: {"decision": "no_support", "why": "SENTINEL-REASON another topic", "chunks": []}
        for doc in DOCS
    }
    for doc in listed:
        out[doc]["chunks"] = [
            {"chunk_id": CHUNK[doc], "decision": "no_support", "why": "SENTINEL-REASON a mention"}
        ]
    if ruling != "unanswerable":
        decision = "supports" if ruling == "answerable" else "undecided"
        extra = {} if decision == "supports" else {"why": "SENTINEL-REASON unclear"}
        out[on] |= {"decision": decision, "chunks": [cite(on) | {"decision": decision} | extra]}
    return {"ruling": ruling, "rationale": "SENTINEL-REASON as below", "documents": out}


class World:
    """The whole chain as plain data. Of 40 items, 1 and 4 to 12 are `answerable` to pass A:
    1: pass B says `unanswerable`; both adjudicators say `answerable`, so it stays that;
    2: pass B could not label it, and both lists are empty; one adjudicator is undecided: excluded;
    3: both passes say `unanswerable`, and the omission check found D: it becomes `answerable`;
    4: both say `answerable`, on different chunks: not a trigger;
    5: both say `answerable`, on the same chunk: not a trigger."""

    def __init__(self, repo: Path) -> None:
        self.repo = repo
        n40 = range(1, 41)
        yes = {1, *range(4, 13)}
        self.first = self.set_file({n: "answerable" if n in yes else "unanswerable" for n in n40})
        self.current = copy.deepcopy(self.first)
        self.current["questions"].pop(1)
        self.current["questions"][1]["label"] = "answerable"
        self.relabel: dict[str, Any] = {
            "set": NAME, "seed": 7, "label": "label", "snapshot_ids": dict(IDS),
            "items": [{"id": blind(n), "language": "en", "question": asked(n),
                       "label": "answerable" if n in yes - {1} else "unanswerable"}
                      for n in reversed(n40)],
        }  # fmt: skip
        self.mapping: dict[str, Any] = {
            "set": NAME, "source": SET_FILE, "source_sha256": None, "seed": 7,
            "ids": {blind(n): item(n) for n in n40},
        }  # fmt: skip
        self.a = self.evidence(
            "A", {item(n): (asked(n), documents(A if n in yes else "")) for n in n40}
        )
        self.b = self.evidence(
            "B", {blind(n): (asked(n), documents(A if n in yes - {1} else "")) for n in n40}
        )
        row(self.b, blind(4))["documents"] = documents(B)
        self.cannot(2)
        self.omission = self.evidence(
            "omission", {item(n): (asked(n), documents(D if n == 3 else "")) for n in n40}
        )
        self.proposals: dict[str, Any] = {"set": NAME, "version": "v1", "items": [
            {"id": item(1), "question": asked(1), "agreed": [], "disputed": [CHUNK[A]]},
            {"id": item(2), "question": asked(2), "agreed": [], "disputed": []},
            {"id": item(3), "question": asked(3), "agreed": [], "disputed": [CHUNK[D]]},
        ]}  # fmt: skip
        self.r1 = self.rulings(1, {1: ruled("answerable", A), 2: ruled("undecided"),
                                   3: ruled("answerable", on=D)})  # fmt: skip
        self.r2 = self.rulings(2, {1: ruled("answerable", A), 2: ruled("unanswerable"),
                                   3: ruled("answerable", on=D)})  # fmt: skip
        self.adjudication: dict[str, Any] = {
            "set": NAME, "version": "v1", "snapshot_ids": dict(IDS),
            "dropped_before_l": [], "corrections": {}, "items": [],
        }  # fmt: skip
        self.compile(1, "labelled", "answerable")
        self.compile(2, "excluded", "an adjudicator was undecided")
        self.compile(3, "labelled", "answerable")
        self.skip: set[str] = set()  # file names not written
        self.raw: dict[str, str] = {}  # file name -> text written instead

    @staticmethod
    def set_file(labels: dict[int, str]) -> dict[str, Any]:
        return {
            "snapshot_ids": dict(IDS),
            "questions": [{"id": item(n), "language": "en", "question": asked(n), "label": label}
                          for n, label in labels.items()],
        }  # fmt: skip

    @staticmethod
    def evidence(stage: str, items: dict[str, tuple[str, Any]]) -> dict[str, Any]:
        return {"set": NAME, "version": "v1", "stage": stage, "snapshot_ids": dict(IDS),
                "items": [{"id": i, "question": q, "documents": d}
                          for i, (q, d) in items.items()]}  # fmt: skip

    @staticmethod
    def rulings(who: int, given: dict[int, Any]) -> dict[str, Any]:
        return {"set": NAME, "version": "v1", "adjudicator": who, "snapshot_ids": dict(IDS),
                "items": [{"id": item(n), "question": asked(n)} | r
                          for n, r in given.items()]}  # fmt: skip

    def cannot(self, n: int) -> None:
        """Pass B records that it can't label item n."""
        row(self.relabel, blind(n)).pop("label", None)
        row(self.b, blind(n)).update(
            cannot_label={"reason": "SENTINEL-REASON can't settle it"},
            documents=documents(undecided=A),
        )

    def adjudicate(self, n: int, one: Any, two: Any, outcome: str, result: str) -> None:
        """Item n, on which pass B recorded an inability, with its two rulings and its outcome."""
        self.cannot(n)
        self.proposals["items"].append(
            {"id": item(n), "question": asked(n), "agreed": [], "disputed": []}
        )
        for body, given in ((self.r1, one), (self.r2, two)):
            body["items"].append({"id": item(n), "question": asked(n)} | given)
        self.compile(n, outcome, result)
        if outcome == "excluded":
            self.current["questions"].remove(row(self.current, item(n)))
        else:
            row(self.current, item(n))["label"] = result

    def compile(self, n: int, outcome: str, result: str) -> None:
        copied = [{k: v for k, v in row(r, item(n)).items() if k not in ("id", "question")}
                  for r in (self.r1, self.r2)]  # fmt: skip
        self.adjudication["items"].append(copy.deepcopy(
            {"id": item(n), "adjudicator_1": copied[0], "adjudicator_2": copied[1],
             "outcome": outcome, "label" if outcome == "labelled" else "reason": result}
        ))  # fmt: skip

    def nothing_to_adjudicate(self) -> None:
        for n in (1, 2, 3):
            label = "answerable" if n == 1 else "unanswerable"
            row(self.relabel, blind(n))["label"] = label
            row(self.b, blind(n)).pop("cannot_label", None)
            row(self.b, blind(n))["documents"] = documents(A if n == 1 else "")
        row(self.omission, item(3))["documents"] = documents()
        self.current = copy.deepcopy(self.first)
        for body in (self.proposals, self.adjudication):
            body["items"] = []

    def write(self, stage: str) -> None:
        final = stage == "final"
        bodies = {
            f"{ANN}/first-labels.yaml": self.first if final else None,
            SET_FILE: self.current if final else self.first,
            f"{ANN}/relabel.yaml": self.relabel,
            f"{ANN}/evidence-a.yaml": self.a,
            f"{ANN}/evidence-b.yaml": self.b,
            f"{ANN}/omission-check.yaml": self.omission,
            f"{ANN}/adjudication.yaml": self.adjudication,
            "out/proposals.yaml": self.proposals,
            "out/r1.yaml": self.r1,
            "out/r2.yaml": self.r2,
            "content/seed/kb/review-manifest.yaml": manifest(),
        }
        for file, body in bodies.items():
            if body is not None:
                self._put(file, dumped(body))
        for collection in COLLECTIONS:
            self._put(f"out/{collection}.json", json.dumps(export(collection)))
        self._put(
            f"{ANN}/guideline.md", "**UNA-P1**, **UNA-P2, support**, UNA-P3, UNA-P4 (removed)"
        )
        labelled = self.repo / (f"{ANN}/first-labels.yaml" if final else SET_FILE)
        mapping = dict(self.mapping)
        if mapping["source_sha256"] is None and labelled.is_file():
            mapping["source_sha256"] = sets.sha256_file(labelled)
        self._put(f"{ANN}/mapping.yaml", dumped(mapping))

    def _put(self, file: str, text: str) -> None:
        path = self.repo / file
        if path.name in self.skip:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.raw.get(path.name, text), encoding="utf-8")


class _NoAliases(yaml.SafeDumper):
    def ignore_aliases(self, data: Any) -> bool:
        return True


def dumped(body: Any) -> str:
    return yaml.dump(body, Dumper=_NoAliases, sort_keys=False, allow_unicode=True)


def manifest() -> dict[str, Any]:
    listed = [(doc, CORPUS[doc][0], "approved") for doc in DOCS]
    return {
        "snapshots": {c: {"snapshot_id": i, "approved_by": "t"} for c, i in IDS.items()},
        "documents": [
            {"doc_id": doc, "collection": c, "path": f"{c}/{n}.md", "version": "v1",
             "effective_from": "2026-01-01", "effective_to": None, "status": status, "by": "t",
             "at": "2026-01-01"}
            for n, (doc, c, status) in enumerate([*listed, ("SENTINEL-DOC:p", "tax", "pending")])
        ],
    }  # fmt: skip


def export(collection: str) -> dict[str, Any]:
    return {
        "collection": collection,
        "snapshot_id": f"{collection}-2026-01-01",
        "chunks": [
            {"chunk_id": CHUNK[doc], "doc_id": doc, "section_id": "1",
             "section_path": ["SENTINEL-HEADING"], "text": text}
            for doc, (c, text, _) in CORPUS.items() if c == collection
        ],
    }  # fmt: skip


def row(body: dict[str, Any], ident: str) -> Any:
    rows = body["questions"] if "questions" in body else body["items"]
    return next(r for r in rows if r["id"] == ident)


@pytest.fixture
def world(tmp_path: Path, restore_logging: None) -> World:
    return World(tmp_path)


Run = Callable[..., tuple[int, str]]
ARGS = {
    "adjudicator": ["--proposals", "out/proposals.yaml", "--rulings", "out/r1.yaml"],
    "adjudication": ["--proposals", "out/proposals.yaml", "--rulings", "out/r1.yaml",
                     "out/r2.yaml"],
}  # fmt: skip
ARGS["final"] = ARGS["adjudication"]
EXPORTS = [f"out/{c}.json" for c in COLLECTIONS]


@pytest.fixture
def run(world: World, capsys: pytest.CaptureFixture[str]) -> Run:
    def go(stage: str, *args: str, write: bool = True) -> tuple[int, str]:
        if write:
            world.write(stage)
        capsys.readouterr()
        given = list(args) or ARGS.get(stage, [])
        code = sets.main([NAME, stage, "--chunks", *EXPORTS, *given], world.repo)
        got = capsys.readouterr()
        return code, got.out + got.err

    return go


# --- step 1: the schema, the approval record and the registry -------------------------------------
def test_the_prefix_rule_accepts_exactly_what_the_manifest_did() -> None:
    for suffix in ("2026-01-01", "", " "):
        check_snapshot_prefix("tax", f"tax-{suffix}")
    with pytest.raises(ValueError, match=r"^snapshot product-1 must start with tax-$"):
        check_snapshot_prefix("tax", "product-1")


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.pop("snapshot_ids"),
        lambda s: s["snapshot_ids"].pop("tax"),
        lambda s: s["snapshot_ids"].update(other="other-1"),
        lambda s: s["snapshot_ids"].update(tax="product-1"),
        lambda s: s["questions"][0].pop("label"),
        lambda s: s["questions"][0].update(label=None),
        lambda s: s["questions"][0].update(label="undecided"),
        lambda s: s["questions"][0].update(gold_chunk_ids=[]),
    ],
)
def test_the_held_out_schema_refuses(change: Callable[[Any], Any]) -> None:
    body = World.set_file({1: "answerable"})
    HeldOutUnanswerableSet.model_validate(body)
    change(body)
    with pytest.raises(ValidationError):
        HeldOutUnanswerableSet.model_validate(body)


def approvals(**entry: Any) -> dict[str, Any]:
    return {"approvals": [{"set": NAME, "version": "v1", "snapshot_ids": dict(IDS),
                           "decision": "D-7", "approved_on": "2026-01-02"} | entry]}  # fmt: skip


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A repository with this set's file, calibration file, approval record and empty registry."""
    put(tmp_path, SET_FILE, World.set_file({1: "answerable", 2: "unanswerable"}))
    calibration = {"id": "una-01", "language": "en", "question": "Will it rain?"}
    put(tmp_path, sets.CALIBRATION[NAME], {"questions": [calibration]})
    put(tmp_path, sets.APPROVALS, approvals())
    put(tmp_path, REGISTRY, {"sets": []})
    return tmp_path


def put(repo: Path, file: str, body: Any) -> Path:
    path = repo / file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumped(body), encoding="utf-8")
    return path


def test_the_schema_is_chosen_by_location(tree: Path) -> None:
    assert sets.check(tree) == []
    held_out, calibration = tree / SET_FILE, tree / sets.CALIBRATION[NAME]
    assert sets.load(NAME, held_out).snapshot_ids == IDS
    assert sets.load(NAME, calibration).snapshot_ids is None
    # Each schema refuses the other's file.
    held_out.write_text(calibration.read_text())
    with pytest.raises(SetError, match="snapshot_ids: Field required"):
        sets.load(NAME, held_out)
    put(tree, sets.CALIBRATION[NAME], World.set_file({1: "answerable"}))
    with pytest.raises(SetError):
        sets.load(NAME, calibration)


OTHER = IDS | {"tax": "tax-2025-12-31"}


@pytest.mark.parametrize(
    ("record", "problem"),
    [
        (None, "questions.yaml: v1 has no approval in"),
        (approvals(version="v2"), "questions.yaml: v1 has no approval in"),
        (approvals(snapshot_ids=OTHER), "questions.yaml: snapshot_ids are not those approved"),
        (approvals(set="retrieval-tax"), "snapshot-approvals.yaml: approvals.0.set"),
        (approvals(version="1"), "snapshot-approvals.yaml: approvals.0.version"),
        (approvals(decision=" "), "snapshot-approvals.yaml: approvals.0.decision"),
        (approvals(approved_on="soon"), "snapshot-approvals.yaml: approvals.0.approved_on"),
        (approvals(snapshot_ids={"tax": "tax-1"}), "approvals.0.snapshot_ids"),
        ({"approvals": approvals()["approvals"] * 2}, "an id is used twice"),
    ],
)
def test_the_files_snapshots_need_their_own_approval(tree: Path, record: Any, problem: str) -> None:
    (tree / sets.APPROVALS).unlink()
    if record is not None:
        put(tree, sets.APPROVALS, record)
    found = sets.check(tree)
    assert any(problem in p for p in found), found


def test_the_record_is_needed_only_once_the_set_exists_but_always_validated(tree: Path) -> None:
    (tree / SET_FILE).unlink()
    (tree / sets.APPROVALS).unlink()
    assert sets.check(tree) == []
    put(tree, sets.APPROVALS, {"approvals": "x"})
    assert len(sets.check(tree)) == 1


def test_the_registry_names_the_approved_snapshots_for_this_set_only(tree: Path) -> None:
    sha = sets.sha256_file(tree / SET_FILE)
    pack = tree / PACK
    pack.parent.mkdir(parents=True, exist_ok=True)
    pack.write_text(f"`{SET_FILE}`: `{sha}`\n")
    entry = {"set": NAME, "version": "v1", "role": "held-out", "files": {SET_FILE: sha},
             "snapshot_ids": dict(IDS), "items": 2, "pack": PACK, "approved_on": None}  # fmt: skip

    def check(**changed: Any) -> list[str]:
        put(tree, REGISTRY, {"sets": [entry | changed]})
        return sets.check(tree)

    assert check() == []
    assert any("snapshot_ids is missing" in p for p in check(snapshot_ids=None))
    assert any("not those approved for v1" in p for p in check(snapshot_ids=OTHER))
    assert any(
        "snapshot_ids is only for a held-out unanswerable set" in p
        for p in check(set="retrieval-tax")
    )


# --- step 2: the blind copy and agreement ---------------------------------------------------------
def test_the_blind_copy_shows_the_question_and_no_label(tree: Path) -> None:
    made, mapping = sets.blind_copy(tree, NAME, tree / SET_FILE, seed=3)
    assert made["snapshot_ids"] == IDS and "snapshot_id" not in made
    assert [set(r) for r in made["items"]] == [{"id", "language", "question", "label"}] * 2
    assert all(r["label"] is None for r in made["items"])
    assert item(1) not in dumped(made) and "answerable" not in dumped(made["items"])
    assert sorted(mapping["ids"].values()) == [item(1), item(2)]


def test_a_calibration_file_has_no_labels_to_hide_or_compare(tree: Path) -> None:
    path = tree / sets.CALIBRATION[NAME]
    with pytest.raises(SetError, match="has no labels"):
        sets.blind_copy(tree, NAME, path, seed=3)


@pytest.fixture
def agree(world: World, capsys: pytest.CaptureFixture[str]) -> Callable[..., tuple[int, str]]:
    def go(*extra: str) -> tuple[int, str]:
        world.write("A")
        capsys.readouterr()
        args = ["--copy", f"{ANN}/relabel.yaml", "--mapping", f"{ANN}/mapping.yaml", *extra]
        code = sets.main(["agree", NAME, SET_FILE, *args], world.repo)
        got = capsys.readouterr()
        return code, got.out + got.err

    return go


EVIDENCE_B = ("--evidence", f"{ANN}/evidence-b.yaml")


def test_38_of_40_agree_and_37_do_not_with_inabilities_counted(world: World, agree: Any) -> None:
    code, out = agree(*EVIDENCE_B)  # item 1's labels differ, and item 2 has an inability
    assert code == 0 and "38" in out and "95.00%" in out and "could not label: 1" in out
    world.cannot(20)
    code, out = agree(*EVIDENCE_B)
    assert code == 1 and "92.50%" in out and "could not label: 2" in out
    assert "SENTINEL" not in out


def test_agree_needs_pass_bs_evidence_for_this_set_only(world: World, agree: Any) -> None:
    code, out = agree()
    assert code == 2 and "needs --evidence" in out
    code = sets.main(["agree", "retrieval-tax", SET_FILE, "--copy", "x", "--mapping", "y",
                      *EVIDENCE_B], world.repo)  # fmt: skip
    assert code == 2


@pytest.mark.parametrize(
    ("change", "refusal"),
    [
        (lambda w: row(w.relabel, blind(9)).pop("label"), "no label, and no recorded inability"),
        (lambda w: row(w.relabel, blind(9)).update(label=None), "not relabelled"),
        (lambda w: row(w.relabel, blind(2)).update(label=None), "not relabelled"),
        (lambda w: row(w.relabel, blind(2)).update(label="answerable"), "beside a recorded"),
        (lambda w: row(w.relabel, blind(9)).update(label="undecided"), "not relabelled"),
        (lambda w: w.relabel["snapshot_ids"].update(tax="tax-2"), "different snapshot_ids"),
        (lambda w: row(w.b, blind(2))["cannot_label"].update(reason=" "), "no recorded inability"),
    ],
)
def test_agree_refuses_an_unfinished_relabel(
    world: World, agree: Any, change: Change, refusal: str
) -> None:
    change(world)
    code, out = agree(*EVIDENCE_B)
    assert code == 2 and refusal in out


# --- the clean chain ------------------------------------------------------------------------------
STAGES = list(sets.UNANSWERABLE_STAGES)
READ = {
    "A": {"questions.yaml", "evidence-a.yaml"},
    "B": {"relabel.yaml", "evidence-b.yaml"},
    "adjudicator": {"proposals.yaml", "r1.yaml"},
}
READ["omission"] = READ["A"] | READ["B"] | {"mapping.yaml", "omission-check.yaml"}
READ["adjudication"] = READ["omission"] | {"adjudication.yaml", "proposals.yaml", "r1.yaml",
                                           "r2.yaml"}  # fmt: skip
READ["final"] = READ["adjudication"] | {"first-labels.yaml"}
SHARED = {"regulatory.json", "product.json", "tax.json", "review-manifest.yaml", "guideline.md"}


@pytest.mark.parametrize("stage", STAGES)
def test_a_clean_chain_passes_hashes_its_inputs_and_changes_none(
    world: World, run: Run, stage: str
) -> None:
    world.write(stage)
    files = {p: p.read_bytes() for p in world.repo.rglob("*") if p.is_file()}
    code, out = run(stage, write=False)
    assert code == 0, out
    assert out.splitlines()[-1] == f"unanswerable {stage}: PASS {TAIL}"
    assert "SENTINEL" not in out
    assert {p: p.read_bytes() for p in world.repo.rglob("*") if p.is_file()} == files
    hashed = {
        Path(m[1]).name: m[2] for m in re.finditer(r"^sha256 (.+): ([0-9a-f]{64})$", out, re.M)
    }
    assert set(hashed) == SHARED | READ[stage]
    for path in files:
        if path.name in hashed:
            assert hashed[path.name] == sets.sha256_file(path)


@pytest.mark.parametrize(
    ("stage", "file"), [(s, f) for s in STAGES for f in sorted(READ[s] | SHARED)]
)
def test_a_missing_file_is_refused(world: World, run: Run, stage: str, file: str) -> None:
    world.skip = {file}
    code, out = run(stage)
    assert code == 2 and f"{file}: cannot read" in out


@pytest.mark.parametrize(
    ("stage", "body", "file"),
    [
        ("A", "first", "questions.yaml"), ("A", "a", "evidence-a.yaml"),
        ("B", "relabel", "relabel.yaml"), ("B", "b", "evidence-b.yaml"),
        ("omission", "omission", "omission-check.yaml"), ("adjudicator", "r1", "r1.yaml"),
        ("adjudication", "adjudication", "adjudication.yaml"),
        ("final", "current", "questions.yaml"),
    ],
)  # fmt: skip
def test_every_file_names_the_approved_snapshots(
    world: World, run: Run, stage: str, body: str, file: str
) -> None:
    getattr(world, body)["snapshot_ids"] = dict(OTHER)
    code, out = run(stage)
    assert code == 1 and f"{file}: snapshot_ids are not the approved snapshots" in out


# --- step 3: the passes ---------------------------------------------------------------------------
def test_the_whole_question_rule() -> None:
    assert una_evidence.answer(["no_support", "supports", "undecided"]) == "answerable"
    assert una_evidence.answer(["no_support", "no_support"]) == "unanswerable"
    assert una_evidence.answer(["no_support", "undecided"]) is None
    assert una_evidence.answer([]) is None


def test_undecided_beside_a_support_keeps_the_label(world: World, run: Run) -> None:
    row(world.a, item(5))["documents"] = documents(A, undecided=C)
    row(world.b, blind(5))["documents"] = documents(A, undecided=C)
    assert run("A")[0] == 0 and run("B")[0] == 0


def doc(body: str, ident: str, name: str) -> Callable[[World], Any]:
    return lambda w: row(getattr(w, body), ident)["documents"][name]


def cited(w: World) -> Any:
    return row(w.a, item(5))["documents"][A]["chunks"][0]


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda w: row(w.a, item(5))["documents"].pop(D), "1 approved document(s) without"),
        (lambda w: row(w.a, item(5))["documents"].update({"SENTINEL-DOC:p": {
            "decision": "no_support"}}), "1 document(s) not approved"),
        (lambda w: cited(w).update(rule="UNA-P4"), "rule not in the guideline"),  # removed
        (lambda w: cited(w).update(rule="UNA-P9"), "rule not in the guideline"),
        (lambda w: cited(w).update(quotes=["may last nine minutes"]), "quote not in its chunk"),
        (lambda w: cited(w).update(quotes=[]), "no quote"),
        (lambda w: cited(w).update(chunk_id="tax:x:1:abcdef"), "chunk not in the export"),
        (lambda w: cited(w).update(cite(B)), "chunk belongs to another document"),
        (lambda w: row(w.a, item(5))["documents"][A]["chunks"].append(cite(A)), "cited twice"),
        (lambda w: row(w.a, item(5))["documents"][A].update(chunks=[]), "supports without a chunk"),
        (lambda w: row(w.a, item(5))["documents"][A].update(why=" "), "a blank one"),
        (lambda w: row(w.a, item(5))["documents"][B].update(chunks=[cite(B)]), "under no_support"),
        (lambda w: row(w.a, item(20)).update(documents=documents(A)), "label does not follow"),
        (lambda w: row(w.a, item(5)).update(documents=documents()), "label does not follow"),
        (lambda w: row(w.a, item(20)).update(documents=documents(undecided=A)), "does not follow"),
        (lambda w: row(w.a, item(20)).update(cannot_label={"reason": "x"}), "only for pass B"),
        (lambda w: row(w.a, item(5)).update(question="Another?"), "question text differs"),
        (lambda w: w.a["items"].pop(4), f"{item(5)}: no evidence"),
        (lambda w: w.a["items"].append(w.a["items"][4]), f"{item(5)}: listed twice"),
        (lambda w: w.a["items"][4].update(id="SENTINEL"), "item 5: not an item of the labels"),
        (lambda w: (w.first["questions"].pop(), w.a["items"].pop()), "39 items, not at least 40"),
    ],
)  # fmt: skip
def test_stage_a_finds(world: World, run: Run, change: Change, problem: str) -> None:
    change(world)
    code, out = run("A")
    assert code == 1 and problem in out, out
    assert "SENTINEL" not in out


@pytest.mark.parametrize("key", ["why", "chunks"])
def test_undecided_needs_its_why_and_its_passage(world: World, run: Run, key: str) -> None:
    del row(world.b, blind(2))["documents"][A][key]
    code, out = run("B")
    assert code == 1 and f"{blind(2)}: undecided with" in out


def test_combined_support_may_carry_a_why(world: World, run: Run) -> None:
    row(world.a, item(5))["documents"][A]["why"] = "SENTINEL-REASON with another chunk"
    code, out = run("A")
    assert code == 0 and "SENTINEL" not in out


@pytest.mark.parametrize(
    ("change", "code", "problem"),
    [
        (lambda w: row(w.b, blind(2)).pop("cannot_label"), 1, "no label, and no cannot_label"),
        (lambda w: row(w.relabel, blind(2)).update(label=None), 2, "a null label is unfinished"),
        (lambda w: row(w.relabel, blind(2)).update(label="unanswerable"), 1, "beside a label"),
        (lambda w: row(w.b, blind(2)).update(documents=documents(A, undecided=B)), 1,
         "cannot_label beside a supports"),
        (lambda w: row(w.b, blind(2)).update(documents=documents()), 1, "no document is undecided"),
        (lambda w: row(w.b, blind(2)).update(cannot_label={"reason": ""}), 1, "without a reason"),
        (lambda w: row(w.b, blind(2)).update(cannot_label=None), 1, "without a reason"),
    ],
)  # fmt: skip
def test_a_missing_label_needs_its_record(
    world: World, run: Run, change: Change, code: int, problem: str
) -> None:
    assert run("B")[0] == 0  # with the record
    change(world)
    got, out = run("B")
    assert got == code and problem in out, out


@pytest.mark.parametrize("stage", ["A", "B", "omission", "adjudicator"])
def test_out_of_scope_and_unknown_fields_are_refused_without_quoting_them(
    world: World, run: Run, stage: str
) -> None:
    body = {"A": world.a, "B": world.b, "omission": world.omission, "adjudicator": world.r1}[stage]
    body["items"][0]["documents"][C]["decision"] = "out_of_scope"
    body["items"][0]["SENTINEL-KEY"] = 1
    code, out = run(stage)
    assert code == 2 and "items.0.documents.?.decision" in out and "SENTINEL" not in out


@pytest.mark.parametrize("stage", ["B", "adjudicator"])
def test_a_session_facing_stage_opens_only_its_own_files(
    world: World, run: Run, stage: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    others = (READ["final"] - READ[stage]) | {"first-labels.yaml"}
    world.raw = dict.fromkeys(others, "\tnot: [yaml")
    world.write(stage)
    opened: list[str] = []
    real = Path.open

    def spy(self: Path, *args: Any, **kwargs: Any) -> Any:
        opened.append(self.name)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", spy)
    code, out = run(stage, write=False)
    assert code == 0, out
    assert READ[stage] <= set(opened) and not others & set(opened)
    assert not any(other in out for other in others)


# --- step 4: the omission check and the two lists -------------------------------------------------
@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda w: row(w.omission, item(5)).update(documents=documents(A)), "a pass selected"),
        (lambda w: row(w.omission, item(4)).update(documents=documents(B)), "a pass selected"),
        (lambda w: row(w.omission, item(9)).update(documents=documents(undecided=B)),
         "the work stops for the owner"),
        (lambda w: w.omission["items"].pop(), f"{item(40)}: no evidence"),
        (lambda w: w.mapping.update(source_sha256="0" * 64), "is not mapping.yaml's source_sha256"),
        (lambda w: w.mapping.update(seed=8), "different seeds"),
        (lambda w: w.mapping.update(source="x.yaml"), "made from another file"),
        (lambda w: w.cannot(20), "agreement: 37 of 40"),
        (lambda w: row(w.a, item(5))["documents"].pop(D), "evidence-a.yaml"),
        (lambda w: row(w.b, blind(5))["documents"].pop(D), "evidence-b.yaml"),
    ],
)  # fmt: skip
def test_the_omission_stage_finds(world: World, run: Run, change: Change, problem: str) -> None:
    change(world)
    code, out = run("omission", "--proposals", "out/new.yaml")
    assert code == 1 and problem in out, out
    assert not (world.repo / "out/new.yaml").exists()  # only a stage that passes writes it


def test_a_passage_a_pass_left_undecided_may_be_a_finding(world: World, run: Run) -> None:
    # It isn't a selected chunk (§3): the omission check examines it like any other.
    row(world.omission, item(2))["documents"] = documents(A)
    code, out = run("omission", "--proposals", "out/new.yaml")
    assert code == 0, out
    made = yaml.safe_load((world.repo / "out/new.yaml").read_text())
    assert row(made, item(2))["disputed"] == [CHUNK[A]]


def test_the_proposals_list_the_three_triggers_and_no_other_item(world: World, run: Run) -> None:
    code, out = run("omission", "--proposals", "out/new.yaml")
    assert code == 0 and f"to adjudicate (3): {item(1)}, {item(2)}, {item(3)}" in out
    text = (world.repo / "out/new.yaml").read_text(encoding="utf-8")
    assert yaml.safe_load(text) == world.proposals  # written by hand in World
    # Item 2's empty lists look like any other entry: the same keys, `[]`, and no comment.
    assert all(list(r) == ["id", "question", "agreed", "disputed"]
               for r in yaml.safe_load(text)["items"])  # fmt: skip
    assert text.count("agreed: []") == 3 and "#" not in text and ": answerable" not in text
    assert "SENTINEL" not in out
    before = text
    code, out = run("omission", "--proposals", "out/new.yaml", write=False)
    assert code == 2 and (world.repo / "out/new.yaml").read_text(encoding="utf-8") == before


def test_agreed_and_disputed_chunks_are_told_apart(world: World, run: Run) -> None:
    both = documents(A)
    both[C] = {"decision": "supports", "chunks": [cite(C)]}
    row(world.a, item(5))["documents"] = both
    row(world.omission, item(5))["documents"] = documents(D)
    assert run("omission", "--proposals", "out/new.yaml")[0] == 0
    made = row(yaml.safe_load((world.repo / "out/new.yaml").read_text()), item(5))
    assert made["agreed"] == [CHUNK[A]] and made["disputed"] == sorted([CHUNK[C], CHUNK[D]])


def test_the_chosen_list_comes_before_the_omission_check_and_names_no_pass(
    world: World, run: Run
) -> None:
    world.skip = {"omission-check.yaml"}
    code, out = run("omission", "--chosen", "out/chosen.yaml")
    assert code == 0 and "omission --chosen, omission-check.yaml not read: PASS" in out
    text = (world.repo / "out/chosen.yaml").read_text(encoding="utf-8")
    made = yaml.safe_load(text)
    assert len(made["items"]) == 40 and ": answerable" not in text and "decision" not in text
    assert row(made, item(4)) == {
        "id": item(4), "question": asked(4), "chosen": sorted([CHUNK[A], CHUNK[B]])
    }  # fmt: skip
    assert row(made, item(2))["chosen"] == []  # an undecided chunk isn't a chosen one


# --- step 5: each adjudicator's file --------------------------------------------------------------
def test_the_adjudicators_empty_lists_still_need_every_document(world: World, run: Run) -> None:
    del row(world.r1, item(2))["documents"][D]
    code, out = run("adjudicator")
    assert code == 1 and "1 approved document(s) without a decision" in out


def part(n: int, name: str, chunk: int | None = None) -> Callable[[World], Any]:
    def find(w: World) -> Any:
        found = row(w.r1, item(n))["documents"][name]
        return found if chunk is None else found["chunks"][chunk]

    return find


@pytest.mark.parametrize(
    ("where", "key", "problem"),
    [
        (lambda w: row(w.r1, item(1)), "rationale", "no rationale"),
        (part(1, A), "why", "no why"),  # supports
        (part(1, B), "why", "no why"),  # no_support
        (part(2, A), "why", "no why"),  # undecided
        (part(1, A, 0), "rule", "rule not in the guideline"),
        (part(1, A, 0), "quotes", "no quote"),
        (part(2, A, 0), "rule", "rule not in the guideline"),
        (part(2, A, 0), "quotes", "no quote"),
        (part(2, A, 0), "why", "no why"),
        (part(1, A), "chunks", "does not follow from its chunks"),
        (part(2, A), "chunks", "does not follow from its chunks"),
        (lambda w: row(w.r1, item(1))["documents"], C, "without a decision"),
    ],
)  # fmt: skip
def test_removing_any_one_required_part_of_a_ruling_fails(
    world: World, run: Run, where: Callable[[World], Any], key: str, problem: str
) -> None:
    del where(world)[key]
    code, out = run("adjudicator")
    assert code == 1 and problem in out, out
    assert "SENTINEL" not in out


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        # A listed chunk without a decision, on an otherwise complete ruling.
        (lambda w: row(w.r1, item(1)).update(ruled("unanswerable")), "1 listed chunk(s) without"),
        # A listed chunk that doesn't support still says why.
        (lambda w: (row(w.r1, item(1)).update(ruled("unanswerable", A)),
                    part(1, A, 0)(w).pop("why")), "no why"),
        (lambda w: row(w.r1, item(1)).update(ruling="unanswerable"), "ruling does not follow"),
        (lambda w: row(w.r1, item(2)).update(ruling="unanswerable"), "ruling does not follow"),
        (lambda w: row(w.r1, item(2)).update(ruling="answerable"), "ruling does not follow"),
        (lambda w: part(1, A)(w).update(decision="no_support"), "does not follow from its chunks"),
        (lambda w: part(1, B)(w).update(decision="supports"), "does not follow from its chunks"),
        (lambda w: part(1, B)(w).update(decision="undecided"), "does not follow from its chunks"),
        (lambda w: part(1, A, 0)(w).update(quotes=["nine minutes"]), "quote not in its chunk"),
        (lambda w: part(1, A, 0)(w).update(rule="UNA-P4"), "rule not in the guideline"),
        (lambda w: part(1, B)(w)["chunks"].append(part(1, A, 0)(w)), "belongs to another document"),
        (lambda w: w.r1["items"].pop(1), f"{item(2)}: no ruling"),
        (lambda w: w.r1["items"].append(w.r1["items"][0]), f"{item(1)}: listed twice"),
        (lambda w: w.r1["items"].append({"id": item(9), "question": asked(9)} | ruled(
            "unanswerable")), "item 4: not an item of the proposals"),
        (lambda w: row(w.r1, item(1)).update(question="Another?"), "question text differs"),
    ],
)  # fmt: skip
def test_the_adjudicator_stage_finds(world: World, run: Run, change: Change, problem: str) -> None:
    change(world)
    code, out = run("adjudicator")
    assert code == 1 and problem in out, out
    assert "SENTINEL" not in out


def mention(w: World) -> Any:
    """Item 1's ruling with its listed chunk rejected, and that `no_support` chunk."""
    row(w.r1, item(1)).update(ruled("unanswerable", A))
    return part(1, A, 0)(w)


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        # Null and blank values are unexpected fields too.
        *((lambda w, v=v: part(1, A, 0)(w).update(why=v), "a why on a supporting chunk")
          for v in ("SENTINEL-REASON", "", None)),
        *((lambda w, v=v: mention(w).update(v), "a rule or quote without support")
          for v in ({"rule": "UNA-P2"}, {"rule": None}, {"quotes": ["SENTINEL"]}, {"quotes": []})),
    ],
)  # fmt: skip
def test_a_field_a_ruled_chunk_should_not_have_is_refused(
    world: World, run: Run, change: Change, problem: str
) -> None:
    change(world)
    code, out = run("adjudicator")
    assert code == 1 and problem in out, out
    assert "SENTINEL" not in out


@pytest.mark.parametrize(
    "where",
    [
        lambda w: w.r1,
        lambda w: row(w.r1, item(1)),
        part(1, A),
        part(1, A, 0),
        lambda w: compiled(w, 1),
        lambda w: compiled(w, 1)["adjudicator_1"],
        lambda w: compiled(w, 1)["adjudicator_1"]["documents"][A],
        lambda w: compiled(w, 1)["adjudicator_1"]["documents"][A]["chunks"][0],
    ],
)
def test_an_unknown_field_is_refused_at_every_level_of_a_ruling(
    world: World, run: Run, where: Callable[[World], Any]
) -> None:
    where(world)["SENTINEL-FIELD"] = "x"
    code, out = run("adjudication")
    assert code == 2 and "Extra inputs are not permitted" in out and "SENTINEL" not in out


def test_an_adjudicators_supports_wins_over_an_undecided_document(world: World, run: Run) -> None:
    given = ruled("answerable")
    given["documents"][C] = ruled("undecided", on=C)["documents"][C]
    row(world.r1, item(1)).update(given)
    assert run("adjudicator")[0] == 0


# --- from two rulings to a label ------------------------------------------------------------------
YES, NO, OPEN = "answerable", "unanswerable", "undecided"
PAIRS = [
    (YES, YES, "labelled", "answerable"),
    (NO, NO, "labelled", "unanswerable"),
    (YES, NO, "excluded", "the adjudicators' rulings differ"),
    (NO, YES, "excluded", "the adjudicators' rulings differ"),
    (YES, OPEN, "excluded", "an adjudicator was undecided"),
    (OPEN, YES, "excluded", "an adjudicator was undecided"),
    (NO, OPEN, "excluded", "an adjudicator was undecided"),
    (OPEN, NO, "excluded", "an adjudicator was undecided"),
    (OPEN, OPEN, "excluded", "an adjudicator was undecided"),
]


@pytest.mark.parametrize(("one", "two", "outcome", "result"), PAIRS)
def test_all_nine_pairs_of_rulings(one: Any, two: Any, outcome: str, result: str) -> None:
    label, reason = (result, None) if outcome == "labelled" else (None, result)
    assert una_evidence.settle(one, two) == (outcome, label, reason)


def compiled(w: World, n: int) -> Any:
    return row(w.adjudication, item(n))


BOTH = ["adjudication", "final"]


@pytest.mark.parametrize("stage", BOTH)
@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda w: compiled(w, 1)["adjudicator_1"].update(rationale="SENTINEL edited"),
         f"{item(1)}: adjudicator 1's ruling differs from the frozen file"),
        (lambda w: compiled(w, 2).update(adjudicator_2=compiled(w, 2)["adjudicator_1"]),
         f"{item(2)}: adjudicator 2's ruling differs from the frozen file"),
        # A field the frozen file doesn't have, even a null one, isn't "copied unchanged".
        (lambda w: compiled(w, 1)["adjudicator_1"]["documents"][A]["chunks"][0].update(why=None),
         f"{item(1)}: adjudicator 1's ruling differs from the frozen file"),
        (lambda w: compiled(w, 1)["adjudicator_2"]["documents"][B].pop("chunks"),
         f"{item(1)}: adjudicator 2's ruling differs from the frozen file"),
        (lambda w: compiled(w, 1).update(outcome="excluded"), "its outcome is not the derived one"),
        (lambda w: compiled(w, 1).update(label="unanswerable"), "its label is not the derived one"),
        (lambda w: compiled(w, 1).pop("label"), "its label is not the derived one"),
        (lambda w: compiled(w, 2).update(label="unanswerable"), "its label is not the derived one"),
        (lambda w: compiled(w, 2).update(reason="the adjudicators' rulings differ"),
         "its reason is not the derived one"),
        (lambda w: w.adjudication["items"].pop(0), "adjudicated, and is not listed"),
        (lambda w: w.adjudication["items"].append(w.adjudication["items"][0]), "listed twice"),
        (lambda w: w.adjudication["items"].append(compiled(w, 1) | {"id": item(9)}),
         "item 4: not an adjudicated item"),
        (lambda w: row(w.proposals, item(1)).update(disputed=[]), "proposals.yaml: not what"),
        (lambda w: w.proposals["items"].pop(), "proposals.yaml: not what"),
        (lambda w: row(w.r2, item(1)).update(rationale=""), "adjudicator 2: "),
        (lambda w: w.adjudication.update(corrections={item(9): "SENTINEL new words?"}),
         "do not have the approved wording"),
        (lambda w: w.adjudication.update(corrections={"SENTINEL": "x"}), "correction 1: not an"),
    ],
)  # fmt: skip
def test_adjudication_and_final_find(
    world: World, run: Run, stage: str, change: Change, problem: str
) -> None:
    change(world)
    code, out = run(stage)
    assert code == 1 and problem in out, out
    assert "SENTINEL" not in out


@pytest.mark.parametrize("stage", BOTH)
def test_an_approved_correction_the_first_labels_already_carry_is_accepted(
    world: World, run: Run, stage: str
) -> None:
    world.adjudication["corrections"] = {item(9): asked(9)}
    assert run(stage)[0] == 0


@pytest.mark.parametrize("stage", BOTH)
@pytest.mark.parametrize("words", [asked(9) + " ", asked(9).lower(), asked(9)[:-1], ""])
def test_a_correction_must_be_the_first_labels_exact_wording(
    world: World, run: Run, stage: str, words: str
) -> None:
    world.adjudication["corrections"] = {item(9): words}
    code, out = run(stage)
    assert code == 1 and f"{item(9)}: the first labels do not have the approved wording" in out


def test_rewording_the_first_labels_too_does_not_admit_a_later_change(
    world: World, run: Run
) -> None:
    # The blind copy's mapping pins the first-labelled bytes, so both files changing is found.
    world.write("adjudication")
    world.mapping["source_sha256"] = sets.sha256_file(world.repo / SET_FILE)
    assert run("final")[0] == 0
    for body, i in (
        (world.first, item(9)),
        (world.current, item(9)),
        (world.a, item(9)),
        (world.relabel, blind(9)),
        (world.b, blind(9)),
        (world.omission, item(9)),
    ):
        row(body, i)["question"] = "SENTINEL new?"
    world.adjudication["corrections"] = {item(9): "SENTINEL new?"}
    code, out = run("final")
    assert code == 1 and "its SHA-256 is not mapping.yaml's source_sha256" in out
    assert "SENTINEL" not in out


@pytest.mark.parametrize(
    ("rulings", "refusal"),
    [
        (["out/r2.yaml", "out/r1.yaml"], "needs adjudicator 1's file, then 2's"),
        (["out/r1.yaml", "out/r1.yaml"], "needs adjudicator 1's file, then 2's"),
        ([], "needs adjudicator 1's file, then 2's"),
    ],
)
def test_adjudication_needs_both_frozen_files(
    world: World, run: Run, rulings: list[str], refusal: str
) -> None:
    given = ["--rulings", *rulings] if rulings else []
    code, out = run("adjudication", "--proposals", "out/proposals.yaml", *given)
    assert code == 2 and refusal in out


@pytest.mark.parametrize("stage", BOTH)
def test_with_nothing_to_adjudicate_no_session_and_no_item(
    world: World, run: Run, stage: str
) -> None:
    world.nothing_to_adjudicate()
    code, out = run(stage, "--proposals", "out/proposals.yaml")
    assert code == 0 and "adjudicated: 0" in out, out
    code, out = run(stage)  # with two ruling files
    assert code == 2 and "none, as nothing is adjudicated" in out


@pytest.mark.parametrize("stage", BOTH)
@pytest.mark.parametrize(("dropped", "code"), [(3, 0), (4, 1)])
def test_drops_and_exclusions_share_the_limit_of_four(
    world: World, run: Run, stage: str, dropped: int, code: int
) -> None:
    world.adjudication["dropped_before_l"] = [item(90 + n) for n in range(dropped)]  # and item 2
    got, out = run(stage)
    assert got == code and ("not at most 4" in out) == bool(code), out


def grow(w: World, to: int) -> None:
    """More items both passes agree on, so more inabilities still pass the 95% rule."""
    for n in range(41, to + 1):
        for body in (w.first, w.current):
            body["questions"].append(
                {"id": item(n), "language": "en", "question": asked(n), "label": "unanswerable"}
            )
        ident = f"b-{n:04d}"
        w.relabel["items"].append(
            {"id": ident, "language": "en", "question": asked(n), "label": "unanswerable"}
        )
        w.mapping["ids"][ident] = item(n)
        for body, i in ((w.a, item(n)), (w.b, ident), (w.omission, item(n))):
            body["items"].append({"id": i, "question": asked(n), "documents": documents()})


@pytest.mark.parametrize("stage", BOTH)
@pytest.mark.parametrize(("more", "code"), [(3, 0), (4, 1)])
def test_a_fifth_exclusion_fails(world: World, run: Run, stage: str, more: int, code: int) -> None:
    grow(world, 120)
    differ = "the adjudicators' rulings differ"
    for n in range(20, 20 + more):  # beside item 2
        world.adjudicate(n, ruled(YES), ruled(NO), "excluded", differ)
    got, out = run(stage)
    assert got == code and ("0 dropped and 5 excluded, not at most 4" in out) == bool(code), out


@pytest.mark.parametrize("stage", BOTH)
@pytest.mark.parametrize(("left", "code"), [(10, 0), (9, 1)])
def test_the_floor_of_ten_unanswerable_items(
    world: World, run: Run, stage: str, left: int, code: int
) -> None:
    # Of items 13 to 40, the first `left` stay `unanswerable` and both passes support the rest.
    for n in range(13 + left, 41):
        for body, i in (
            (world.first, item(n)),
            (world.current, item(n)),
            (world.relabel, blind(n)),
        ):
            row(body, i)["label"] = "answerable"
        for body, i in ((world.a, item(n)), (world.b, blind(n))):
            row(body, i)["documents"] = documents(A)
    got, out = run(stage)
    assert got == code and (f"the floor: {left} item(s)" in out) == bool(code), out


# --- `final`: the changed set file ----------------------------------------------------------------
@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda w: row(w.current, item(3)).update(label=NO), "its label is not the derived one"),
        (lambda w: row(w.current, item(20)).update(label=YES), "its label is not the derived one"),
        (lambda w: w.current["questions"].pop(), f"{item(40)}: missing"),
        (lambda w: w.current["questions"].append(row(w.first, item(2))), "not a derived item"),
        (lambda w: row(w.current, item(9)).update(question="SENTINEL new?"), "text changed after"),
        (lambda w: row(w.current, item(9)).update(question=asked(9) + " "), "text changed after"),
        # Listing it doesn't help: §8.5 repeats the blind copy instead.
        (lambda w: (row(w.current, item(9)).update(question="SENTINEL new?"),
                    w.adjudication.update(corrections={item(9): "SENTINEL new?"})),
         "text changed after"),
        (lambda w: row(w.current, item(9)).update(language="hi"), "language changed"),
        (lambda w: w.current["questions"].reverse(), "in another order"),
    ],
)  # fmt: skip
def test_any_other_change_to_the_set_file_fails_final(
    world: World, run: Run, change: Change, problem: str
) -> None:
    change(world)
    code, out = run("final")
    assert code == 1 and problem in out, out
    assert "SENTINEL" not in out


def test_adjudication_passes_before_the_set_file_changes(world: World, run: Run) -> None:
    # §8.6: it reads the unchanged set file, and has nothing to say about a pending label change.
    assert run("adjudication")[0] == 0
    code, out = run("final")
    assert code == 0 and f"excluded (1): {item(2)}" in out and "items: 39" in out


# --- the arguments --------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("stage", "args"),
    [
        ("A", ["--proposals", "out/proposals.yaml"]),
        ("B", ["--rulings", "out/r1.yaml"]),
        ("final", ["--proposals", "out/proposals.yaml", "--chosen", "out/x.yaml"]),
        ("omission", ["--chosen", "out/x.yaml", "--proposals", "out/y.yaml"]),
        ("adjudicator", ["--rulings", "out/r1.yaml"]),
        ("adjudicator", ["--proposals", "out/proposals.yaml"]),
        ("adjudication", ["--rulings", "out/r1.yaml", "out/r2.yaml"]),
        ("adjudication", ["--proposals", "out/proposals.yaml", "--rulings", "out/r1.yaml"]),
    ],
)
def test_an_argument_a_stage_does_not_use_or_lacks_is_refused(
    world: World, run: Run, stage: str, args: list[str]
) -> None:
    code, out = run(stage, *args)
    assert code == 2 and "PASS" not in out
    assert not (world.repo / "out/x.yaml").exists() and not (world.repo / "out/y.yaml").exists()


def test_exports_in_another_order_are_refused(world: World, capsys: Any) -> None:
    world.write("A")
    assert sets.main([NAME, "A", "--chunks", *EXPORTS[::-1]], world.repo) == 2
    assert "SENTINEL" not in "".join(capsys.readouterr())
