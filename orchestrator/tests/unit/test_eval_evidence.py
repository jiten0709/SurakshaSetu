"""EF-2c.2 Plan D (owner, 2026-12-23; revision 2): the evidence checks of the three retrieval sets.
Everything here is invented: ids, documents, chunk text and questions. It covers:
- a clean chain through the four stages, which changes no input;
- one planted defect per rule, the approved snapshot of every file each stage reads included;
- adjudication: disputed chunks, pass B's unsupported part (PD-5), the derived label and limits;
- stage B's isolation from pass A and the mapping, and `final`'s independence of earlier stages;
- no question, quote, chunk id, document id or reason in stdout, stderr or the logs.

A pass is mechanical. No test here, and nothing the tool prints, says that a label is correct."""

import copy
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from surakshasetu.eval import evidence, sets
from surakshasetu.kb.manifest import load_manifest
from surakshasetu.kb.payload import chunk_id, content_sha256

NAME = "retrieval-tax"
SNAPSHOT = "tax-2026-01-01"
SET_FILE = f"content/eval/sets/{NAME}/v1/questions.yaml"
ANN = f"content/eval/annotation/{NAME}/v1"
DOCS = ["SENTINEL-DOC:a", "SENTINEL-DOC:b", "SENTINEL-DOC:c"]
TEXTS = [
    "SENTINEL-TEXT-ONE the limit is two lakh\n\nin a tax year.",
    "SENTINEL-TEXT-TWO a premium above a tenth of the cover doesn't count.",
    "SENTINEL-TEXT-THREE the new regime allows no deduction.",
]
QUOTES = ["the limit is two lakh in a tax", "a premium above a tenth", "new regime allows no"]
CHUNKS = [
    {
        "chunk_id": chunk_id("tax", doc, "1", content_sha256(text)),
        "doc_id": doc,
        "section_id": "1",
        "section_path": ["SENTINEL-HEADING", "1. Limits"],
        "text": text,
    }
    for doc, text in zip(DOCS, TEXTS, strict=True)
]
C1, C2, C3 = (str(c["chunk_id"]) for c in CHUNKS)
QUOTE = dict(zip([C1, C2, C3], QUOTES, strict=True))
Change = Callable[["World"], None]


def item(n: int) -> str:
    return f"tax-en-v1-{n:04d}"


def blind(n: int) -> str:
    return f"b-{41 - n:04d}"  # any order but the set's


def asked(n: int) -> str:
    return f"SENTINEL-QUESTION-{n} about the limit?"


def cite(chunk: str) -> dict[str, Any]:
    return {"chunk_id": chunk, "rule": "TAX-P1", "quotes": [QUOTE[chunk]]}


def documents(chunks: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for doc, chunk in zip(DOCS, [C1, C2, C3], strict=True):
        hit = chunk in chunks
        out[doc] = (
            {"decision": "supports", "chunks": [cite(chunk)]} if hit else {"decision": "no_support"}
        )
    return out


def supports(chunk: str) -> dict[str, Any]:
    return {"ruling": "supports", "rule": "TAX-P1", "quotes": [QUOTE[chunk]]}


def rejects(ruling: str = "no_support") -> dict[str, Any]:
    return {"ruling": ruling, "reason": "SENTINEL-REASON only a mention"}


def part(assessment: str = "supported", chunk: str = C1) -> dict[str, Any]:
    if assessment == "supported":
        return {"assessment": assessment, "evidence": [cite(chunk)]}
    return {"assessment": assessment, "reason": "SENTINEL-REASON nothing says so"}


def ruled(**chunks: dict[str, Any]) -> dict[str, Any]:
    ids = {"c1": C1, "c2": C2, "c3": C3}
    return {"parts": [part()], "chunks": {ids[k]: v for k, v in chunks.items()}}


class World:
    """One set's whole chain as plain data. By default, of 40 items:
    1: only pass A chose C2, and both adjudicators support it, so its label is C1 and C2;
    2: only pass A chose C2, and the adjudicators differ, so it is excluded;
    3: both passes chose C1, and pass B flagged an unsupported part; neither adjudicator did;
    4: the omission check found C3, and both adjudicators reject it."""

    def __init__(self, repo: Path) -> None:
        self.repo = repo
        n40 = range(1, 41)
        first = {n: [C1, C2] if n in (1, 2) else [C1] for n in n40}
        self.first = self.set_file({n: first[n] for n in n40})
        self.current = self.set_file({n: first[n] for n in n40 if n != 2})
        self.relabel: dict[str, Any] = {
            "set": NAME, "seed": 7, "label": "gold_chunk_ids", "snapshot_id": SNAPSHOT,
            "items": [{"id": blind(n), "language": "en", "question": asked(n),
                       "gold_chunk_ids": [C1]} for n in reversed(n40)],
        }  # fmt: skip
        self.mapping: dict[str, Any] = {
            "set": NAME, "source": SET_FILE, "source_sha256": None, "seed": 7,
            "ids": {blind(n): item(n) for n in n40},
        }  # fmt: skip
        self.a = self.evidence("A", {item(n): (asked(n), first[n]) for n in n40})
        self.b = self.evidence("B", {blind(n): (asked(n), [C1]) for n in n40})
        for row in self.b["items"]:
            row["unsupported_part"] = row["id"] == blind(3)
        self.omission = self.evidence(
            "omission", {item(n): (asked(n), [C3] if n == 4 else []) for n in n40}
        )
        self.adjudication: dict[str, Any] = {
            "set": NAME, "version": "v1", "snapshot_id": SNAPSHOT,
            "dropped_before_l": [], "corrections": {},
            "items": [
                self.ruling(1, ruled(c2=supports(C2)), ruled(c2=supports(C2))),
                self.ruling(2, ruled(c2=supports(C2)), ruled(c2=rejects()), "excluded"),
                self.ruling(3, ruled(), ruled()),
                self.ruling(4, ruled(c3=rejects()), ruled(c3=rejects())),
            ],
        }  # fmt: skip
        self.chunks: dict[str, Any] = {
            "collection": "tax", "snapshot_id": SNAPSHOT, "chunks": copy.deepcopy(CHUNKS)
        }  # fmt: skip
        self.manifest: dict[str, Any] = {
            "snapshots": {"tax": {"snapshot_id": SNAPSHOT, "approved_by": "t"}},
            "documents": [
                {"doc_id": doc, "collection": "tax", "path": f"tax/{n}.md", "version": "v1",
                 "effective_from": "2026-01-01", "effective_to": None, "status": status,
                 "by": "t", "at": "2026-01-01"}
                for n, (doc, status) in enumerate(
                    [*((d, "approved") for d in DOCS), ("SENTINEL-DOC:pending", "pending")]
                )
            ],
        }  # fmt: skip
        self.raw: dict[str, str] = {}  # file name -> text written instead of the body
        self.skip: set[str] = set()  # file names not written

    @staticmethod
    def set_file(labels: dict[int, list[str]]) -> dict[str, Any]:
        return {
            "collection": "tax",
            "snapshot_id": SNAPSHOT,
            "questions": [
                {"id": item(n), "language": "en", "question": asked(n), "gold_chunk_ids": list(g)}
                for n, g in labels.items()
            ],
        }

    @staticmethod
    def evidence(stage: str, items: dict[str, tuple[str, list[str]]]) -> dict[str, Any]:
        return {
            "set": NAME, "version": "v1", "stage": stage, "snapshot_id": SNAPSHOT,
            "items": [{"id": i, "question": q, "documents": documents(g)}
                      for i, (q, g) in items.items()],
        }  # fmt: skip

    @staticmethod
    def ruling(n: int, one: Any, two: Any, outcome: str = "labelled") -> dict[str, Any]:
        reason = "SENTINEL-REASON the rulings differ" if outcome == "excluded" else None
        return {
            "id": item(n), "adjudicator_1": one, "adjudicator_2": two,
            "outcome": outcome, "reason": reason,
        }  # fmt: skip

    def exclude(self, n: int, *, everywhere: bool = True) -> None:
        """Record item n as excluded, and take it out of the current set file."""
        row = next(r for r in self.adjudication["items"] if r["id"] == item(n))
        row |= {"outcome": "excluded", "reason": "SENTINEL-REASON excluded"}
        if everywhere:
            self.current["questions"] = [q for q in self.current["questions"] if q["id"] != item(n)]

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
            "content/seed/kb/review-manifest.yaml": self.manifest,
        }
        for file, body in bodies.items():
            if body is not None:
                self._put(file, yaml.safe_dump(body, sort_keys=False, allow_unicode=True))
        self._put("chunks.json", json.dumps(self.chunks, ensure_ascii=False))
        self._put(f"{ANN}/guideline.md", "- **TAX-P1, support** and **TAX-P3, parts** (TAX-P10)")
        labelled = self.repo / (f"{ANN}/first-labels.yaml" if final else SET_FILE)
        mapping = dict(self.mapping)
        if mapping["source_sha256"] is None and labelled.is_file():
            mapping["source_sha256"] = sets.sha256_file(labelled)
        self._put(f"{ANN}/mapping.yaml", yaml.safe_dump(mapping, sort_keys=False))

    def _put(self, file: str, text: str) -> None:
        path = self.repo / file
        if path.name in self.skip:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.raw.get(path.name, text), encoding="utf-8")


@pytest.fixture
def world(tmp_path: Path, restore_logging: None) -> World:
    return World(tmp_path)


Run = Callable[..., tuple[int, str]]


@pytest.fixture
def run(world: World, capsys: pytest.CaptureFixture[str]) -> Run:
    def go(stage: str, *, write: bool = True, name: str = NAME) -> tuple[int, str]:
        if write:
            world.write(stage)
        capsys.readouterr()
        code = sets.main(["evidence", name, stage, "--chunks", "chunks.json"], world.repo)
        got = capsys.readouterr()
        return code, got.out + got.err

    return go


def row(body: dict[str, Any], ident: str) -> Any:
    return next(r for r in body[next(k for k in ("items", "questions") if k in body)]
                if r["id"] == ident)  # fmt: skip


def docs(body: dict[str, Any], ident: str) -> Any:
    return row(body, ident)["documents"]


# --- the clean chain -----------------------------------------------------------------------------
STAGES = ["A", "B", "omission", "final"]


@pytest.mark.parametrize("stage", STAGES)
def test_a_clean_chain_passes_and_changes_no_input(world: World, run: Run, stage: str) -> None:
    world.write(stage)
    files = {p: p.read_bytes() for p in world.repo.rglob("*") if p.is_file()}
    code, out = run(stage, write=False)
    assert code == 0, out
    # The mechanical and the semantic claim are kept apart on every result (D0, D6).
    assert out.splitlines()[-1] == (
        f"evidence {NAME} {stage}: PASS (mechanical checks only; not proof that any label is"
        " correct)"
    )
    assert {p: p.read_bytes() for p in world.repo.rglob("*") if p.is_file()} == files


READ = {
    "A": ["questions.yaml", "evidence-a.yaml"],
    "B": ["relabel.yaml", "evidence-b.yaml"],
    "omission": ["questions.yaml", "mapping.yaml", "relabel.yaml", "evidence-a.yaml",
                 "evidence-b.yaml", "omission-check.yaml"],
    "final": ["first-labels.yaml", "questions.yaml", "mapping.yaml", "relabel.yaml",
              "evidence-a.yaml", "evidence-b.yaml", "omission-check.yaml", "adjudication.yaml"],
}  # fmt: skip


@pytest.mark.parametrize("stage", STAGES)
@pytest.mark.parametrize("passes", [True, False])
def test_every_input_is_hashed_and_no_other_file_is(
    world: World, run: Run, stage: str, passes: bool
) -> None:
    if not passes:
        world.chunks["chunks"][0]["text"] += " changed"
        world.write(stage)
        code, out = run(stage, write=False)
        assert code == 2 and "chunks.json" in out and "sha256" in out
        return
    _, out = run(stage)
    hashed = dict(
        (Path(m[1]).name, m[2]) for m in re.finditer(r"^sha256 (.+): ([0-9a-f]{64})$", out, re.M)
    )
    shared = {"chunks.json", "review-manifest.yaml", "guideline.md"}
    assert set(hashed) == shared | set(READ[stage])
    for path in world.repo.rglob("*"):
        if path.name in hashed:
            assert hashed[path.name] == sets.sha256_file(path)


def test_the_omission_stage_lists_what_goes_to_adjudication(world: World, run: Run) -> None:
    _, out = run("omission")
    assert f"to adjudicate (4): {', '.join(item(n) for n in (1, 2, 3, 4))}" in out
    assert "agreement: 38 of 40" in out


def test_final_reports_the_exclusions(world: World, run: Run) -> None:
    world.adjudication["items"][0]["adjudicator_1"]["parts"].append(part(chunk=C2))
    code, out = run("final")
    assert code == 0  # different part counts are information only (PD-5)
    assert f"excluded (1): {item(2)}" in out and "different part counts: 1" in out


# --- the approved snapshot, file by file ---------------------------------------------------------
BODY = {
    "questions.yaml": "first", "first-labels.yaml": "first", "relabel.yaml": "relabel",
    "evidence-a.yaml": "a", "evidence-b.yaml": "b", "omission-check.yaml": "omission",
    "adjudication.yaml": "adjudication",
}  # fmt: skip


@pytest.mark.parametrize(
    ("stage", "file"), [(s, f) for s, files in READ.items() for f in files if f != "mapping.yaml"]
)
def test_every_file_names_the_approved_snapshot(
    world: World, run: Run, stage: str, file: str
) -> None:
    body = "current" if (stage, file) == ("final", "questions.yaml") else BODY[file]
    getattr(world, body)["snapshot_id"] = "tax-2025-12-31"
    code, out = run(stage)
    assert code == 1
    assert f"{file}: snapshot_id is not the approved snapshot" in out


@pytest.mark.parametrize("stage", STAGES)
def test_the_export_is_the_approved_snapshots(world: World, run: Run, stage: str) -> None:
    world.chunks["snapshot_id"] = "tax-2025-12-31"
    code, out = run(stage)
    assert code == 2 and "chunks.json: snapshot_id is not the approved snapshot" in out


# --- one planted defect per rule -----------------------------------------------------------------
def _duplicate(rows: list[Any]) -> None:
    rows.append(copy.deepcopy(rows[0]))


def _swap_quote(w: World, quote: str) -> None:
    docs(w.a, item(5))[DOCS[0]]["chunks"][0]["quotes"] = [quote]


EVIDENCE: dict[str, tuple[str, Change, str]] = {
    "39 items": ("A", lambda w: (w.first["questions"].pop(), w.a["items"].pop()),
                 "questions.yaml: 39 items, not at least 40"),
    "a changed word": ("A", lambda w: _swap_quote(w, "the limit is three lakh"),
                       f"evidence-a.yaml: {item(5)} evidence 1: quote not in its chunk"),
    "other case": ("A", lambda w: _swap_quote(w, "The limit is two lakh"),
                   "quote not in its chunk"),
    "the neighbouring chunk's text": ("A", lambda w: _swap_quote(w, QUOTES[1]),
                                      "quote not in its chunk"),
    "the heading": ("A", lambda w: _swap_quote(w, "1. Limits"), "quote not in its chunk"),
    "a blank quote": ("A", lambda w: _swap_quote(w, " \n"), "blank quote"),
    "no quote": ("A", lambda w: docs(w.a, item(5))[DOCS[0]]["chunks"][0].update(quotes=[]),
                 "no quote"),
    "another set's rule": ("A", lambda w: docs(w.a, item(5))[DOCS[0]]["chunks"][0].update(
        rule="REG-P1"), "rule not in the guideline"),
    "a rule that is only a prefix": ("A", lambda w: docs(w.a, item(5))[DOCS[0]]["chunks"][0].update(
        rule="TAX-P"), "rule not in the guideline"),
    "an unknown chunk": ("A", lambda w: docs(w.a, item(5))[DOCS[0]]["chunks"][0].update(
        chunk_id="tax:SENTINEL-DOC:a:1:000000"), "chunk not in the export"),
    "a chunk under another document": ("A", lambda w: docs(w.a, item(5))[DOCS[1]].update(
        decision="supports", chunks=[cite(C1)]), "chunk belongs to another document"),
    "a chunk twice": ("A", lambda w: _duplicate(docs(w.a, item(5))[DOCS[0]]["chunks"]),
                      "chunk cited twice"),
    "a missing document": ("A", lambda w: docs(w.a, item(5)).pop(DOCS[2]),
                           "1 approved document(s) without a decision"),
    "a document outside the snapshot": ("A", lambda w: docs(w.a, item(5)).update(
        {"SENTINEL-DOC:pending": {"decision": "no_support"}}),
        "1 document(s) not approved in this collection"),
    "supports without a chunk": ("A", lambda w: docs(w.a, item(5))[DOCS[1]].update(
        decision="supports"), "supports without a chunk"),
    "no_support with a chunk": ("A", lambda w: docs(w.a, item(5))[DOCS[0]].update(
        decision="no_support"), "a chunk under no_support or out_of_scope"),
    "out_of_scope in tax (PD-3)": ("A", lambda w: docs(w.a, item(5))[DOCS[1]].update(
        decision="out_of_scope"), "out_of_scope is only for retrieval-product"),
    "evidence differs from the label": ("A", lambda w: row(w.first, item(5)).update(
        gold_chunk_ids=[C1, C3]), "evidence chunks differ from the label"),
    "a stale question": ("A", lambda w: row(w.a, item(5)).update(question="Another?"),
                         f"{item(5)}: question text differs"),
    "an item without evidence": ("A", lambda w: w.a["items"].pop(), f"{item(40)}: no evidence"),
    "an item twice": ("A", lambda w: _duplicate(w.a["items"]), f"{item(1)}: listed twice"),
    "an unknown item": ("A", lambda w: w.a["items"].append(
        row(w.a, item(1)) | {"id": "SENTINEL-X"}),
                        "item 41: not an item of the labels"),
    "the flag in pass A (PD-5)": ("A", lambda w: row(w.a, item(5)).update(unsupported_part=False),
                                  "unsupported_part is only for pass B"),
    "the flag in the omission check": ("omission", lambda w: row(w.omission, item(5)).update(
        unsupported_part=True), "omission-check.yaml: " + item(5) + ": unsupported_part is only"),
    "no flag in pass B (PD-5)": ("B", lambda w: row(w.b, blind(5)).pop("unsupported_part"),
                                 f"evidence-b.yaml: {blind(5)}: unsupported_part is missing"),
    "a null flag in pass B": ("B", lambda w: row(w.b, blind(5)).update(unsupported_part=None),
                              "unsupported_part is missing"),
    "[] with evidence": ("B", lambda w: row(w.relabel, blind(5)).update(gold_chunk_ids=[]),
                         "evidence chunks differ from the label"),
    "a label without evidence": ("B", lambda w: row(w.b, blind(5)).update(documents=documents([])),
                                 "evidence chunks differ from the label"),
    "a finding a pass already chose": ("omission", lambda w: docs(w.omission, item(5)).update(
        {DOCS[0]: {"decision": "supports", "chunks": [cite(C1)]}}),
        f"{item(5)}: a finding is a chunk a pass chose"),
    "a finding only pass A chose": ("omission", lambda w: row(w.omission, item(1)).update(
        documents=documents([C2])), f"{item(1)}: a finding is a chunk a pass chose"),
    "a finding only pass B chose": ("omission", lambda w: (
        row(w.relabel, blind(1)).update(gold_chunk_ids=[C1, C3]),
        row(w.b, blind(1)).update(documents=documents([C1, C3])),
        row(w.omission, item(1)).update(documents=documents([C3]))),
        f"{item(1)}: a finding is a chunk a pass chose"),
    "low agreement": ("omission", lambda w: (
        row(w.relabel, blind(5)).update(gold_chunk_ids=[C2]),
        row(w.b, blind(5)).update(documents=documents([C2]))),
        "agreement: 37 of 40 (92.50%) is below"),
    "another seed": ("omission", lambda w: w.mapping.update(seed=8), "different seeds"),
    "another source": ("omission", lambda w: w.mapping.update(source="content/x.yaml"),
                       "mapping.yaml: made from another file"),
    "labels changed since the blind copy": ("omission", lambda w: w.mapping.update(
        source_sha256="0" * 64), "questions.yaml: its SHA-256 is not mapping.yaml's source_sha256"),
    "a reworded relabel": ("omission", lambda w: (
        row(w.relabel, blind(5)).update(question="Reworded?"),
        row(w.b, blind(5)).update(question="Reworded?")), f"{blind(5)}: differs from its item"),
    "a mapping of two items to one": ("omission", lambda w: w.mapping["ids"].update(
        {blind(5): item(6)}), "relabel.yaml: "),
    "an item missing from the relabel": ("omission", lambda w: (
        w.relabel["items"].pop(), w.b["items"].pop(0)), "does not have every item"),
}  # fmt: skip


@pytest.mark.parametrize("defect", EVIDENCE)
def test_each_evidence_defect_is_reported(world: World, run: Run, defect: str) -> None:
    stage, change, line = EVIDENCE[defect]
    change(world)
    code, out = run(stage)
    assert code == 1, out
    assert line in out
    assert out.splitlines()[-1].startswith(f"evidence {NAME} {stage}: FAIL")
    assert "to adjudicate" not in out  # a list from invalid evidence would mean nothing


@pytest.mark.parametrize("defect", [d for d, (s, *_) in EVIDENCE.items() if d != "39 items"])
def test_final_repeats_every_earlier_check_itself(world: World, run: Run, defect: str) -> None:
    # The omission stage passes first: `final` neither needs nor trusts that result (D5).
    assert run("omission")[0] == 0
    EVIDENCE[defect][1](world)
    code, out = run("final")
    assert code == 1, out
    assert "excluded (" not in out


def test_final_needs_no_earlier_stage(world: World, run: Run) -> None:
    assert run("final")[0] == 0


def test_whitespace_runs_are_equal_and_out_of_scope_is_products() -> None:
    corpus = evidence.Corpus("s", frozenset({"d"}), {"c": evidence.Chunk.model_validate(
        {"chunk_id": "c", "doc_id": "d", "section_id": "1", "section_path": ["h"],
         "text": "two\n\n lakh a year"})})  # fmt: skip
    body = {"set": "retrieval-product", "version": "v1", "stage": "A", "snapshot_id": "s",
            "items": [{"id": "i", "question": "q",
                       "documents": {"d": {"decision": "out_of_scope"}}},
                      {"id": "j", "question": "q", "documents": {"d": {"decision": "supports",
                       "chunks": [{"chunk_id": "c", "rule": "PROD-P8", "quotes": ["two lakh  a"]}]}
                       }}
                      ]}  # fmt: skip
    got = evidence.problems(
        evidence.Evidence.model_validate(body),
        {"i": "q", "j": "q"},
        corpus,
        {"PROD-P8"},
        labels={"i": [], "j": ["c"]},
    )
    assert got == []


# --- the export ----------------------------------------------------------------------------------
EXPORT: dict[str, tuple[Change, str]] = {
    "edited text": (lambda w: w.chunks["chunks"][1].update(text="other"),
                    "chunk 2: its id does not match its document, section and text"),
    "a chunk twice": (lambda w: _duplicate(w.chunks["chunks"]), "chunk 4: listed twice"),
    "a document missing": (lambda w: w.chunks["chunks"].pop(), "not the approved ones"),
    "an unapproved document": (lambda w: w.manifest["documents"][1].update(status="pending"),
                               "not the approved ones"),
    "another collection": (lambda w: w.chunks.update(collection="product"), "another collection"),
}  # fmt: skip


@pytest.mark.parametrize("defect", EXPORT)
def test_a_bad_export_is_refused(world: World, run: Run, defect: str) -> None:
    change, line = EXPORT[defect]
    change(world)
    code, out = run("A")
    assert code == 2 and line in out


# --- adjudication (PD-2, PD-5, PD-6, PD-7) -------------------------------------------------------
def adj(w: World, n: int, who: int = 1) -> Any:
    return row(w.adjudication, item(n))[f"adjudicator_{who}"]


ADJUDICATION: dict[str, tuple[Change, str]] = {
    "a flagged item left out": (lambda w: w.adjudication["items"].pop(2),
                                f"{item(3)}: needs adjudication, and is not listed"),
    "a disputed item left out": (lambda w: w.adjudication["items"].pop(0),
                                 f"{item(1)}: needs adjudication, and is not listed"),
    "an item nobody disputed": (lambda w: w.adjudication["items"].append(
        w.ruling(9, ruled(), ruled())), f"{item(9)}: does not need adjudication"),
    "an item twice": (lambda w: _duplicate(w.adjudication["items"]), f"{item(1)}: listed twice"),
    "an unknown item": (lambda w: w.adjudication["items"].append(
        w.ruling(9, ruled(), ruled()) | {"id": "SENTINEL-X"}),
        "item 5: not an item of the first labels"),
    "an unsupported part with evidence": (lambda w: adj(w, 2)["parts"].append(
        part("unsupported") | {"evidence": [cite(C1)]}), "part 2: evidence without support"),
    "a disputed chunk not ruled on": (lambda w: adj(w, 1).update(chunks={}),
                                      f"{item(1)} adjudicator 1: 1 disputed chunk(s) not ruled on"),
    "the second adjudicator's too": (lambda w: adj(w, 1, 2).update(chunks={}),
                                     f"{item(1)} adjudicator 2: 1 disputed chunk(s) not ruled on"),
    "an agreed chunk ruled on (PD-2)": (lambda w: adj(w, 1)["chunks"].update({C1: supports(C1)}),
                                        "1 ruling(s) on a chunk not in dispute"),
    "no parts": (lambda w: adj(w, 3).update(parts=[]),
                 f"{item(3)} adjudicator 1: no part assessed"),
    "no parts from the second": (lambda w: adj(w, 3, 2).update(parts=[]),
                                 f"{item(3)} adjudicator 2: no part assessed"),
    "a supported part without evidence": (lambda w: adj(w, 3)["parts"][0].update(evidence=[]),
                                          "part 1: supported without evidence"),
    "a part citing a chunk not allowed": (lambda w: adj(w, 3)["parts"][0].update(
        evidence=[cite(C2)]), "part 1 evidence 1: a chunk neither agreed nor ruled supports"),
    "a part citing a chunk it rejected": (lambda w: adj(w, 4)["parts"][0].update(
        evidence=[cite(C3)]), "part 1 evidence 1: a chunk neither agreed nor ruled supports"),
    "a part's bad quote": (lambda w: adj(w, 3)["parts"][0]["evidence"][0].update(quotes=["no"]),
                           "part 1 evidence 1: quote not in its chunk"),
    "an unsupported part without a reason": (lambda w: adj(w, 3).update(
        parts=[{"assessment": "unsupported"}]), "part 1: no reason"),
    "a ruling's bad quote": (lambda w: adj(w, 1)["chunks"][C2].update(quotes=["no"]),
                             "ruling 1: quote not in its chunk"),
    "a ruling without a rule": (lambda w: adj(w, 1)["chunks"][C2].update(rule=None),
                                "ruling 1: rule not in the guideline"),
    "a rejection without a reason": (lambda w: adj(w, 4)["chunks"][C3].update(reason=" "),
                                     "ruling 1: no reason"),
    "a rejection with a quote": (lambda w: adj(w, 4)["chunks"][C3].update(quotes=[QUOTES[2]]),
                                 "ruling 1: a rule or quote without support"),
    "an exclusion without a reason": (lambda w: row(w.adjudication, item(2)).update(reason=None),
                                      f"{item(2)}: excluded without a reason"),
    "an excluded item in the set (PD-6)": (lambda w: w.current["questions"].append(
        row(w.first, item(2))), f"questions.yaml: {item(2)}: not a derived item"),
    "a labelled item missing": (lambda w: w.current["questions"].pop(),
                                f"questions.yaml: {item(40)}: missing"),
    "one chunk too many": (lambda w: row(w.current, item(5)).update(gold_chunk_ids=[C1, C3]),
                           f"questions.yaml: {item(5)}: its label is not the derived one"),
    "one chunk too few": (lambda w: row(w.current, item(1)).update(gold_chunk_ids=[C1]),
                          f"questions.yaml: {item(1)}: its label is not the derived one"),
    "a chunk twice in the label": (lambda w: row(w.current, item(5)).update(
        gold_chunk_ids=[C1, C1]), f"{item(5)}: its label is not the derived one"),
    "a silent rewording": (lambda w: row(w.current, item(5)).update(question="Reworded?"),
                           f"{item(5)}: question text changed, and is not in corrections"),
    "a correction that changes nothing": (lambda w: w.adjudication["corrections"].update(
        {item(5): "SENTINEL-REASON spelling"}), f"{item(5)}: a correction that changed nothing"),
    "a correction of no item": (lambda w: w.adjudication["corrections"].update(
        {"SENTINEL-X": "why"}), "correction 1: not an item of the set"),
    "a correction without a reason": (lambda w: (row(w.current, item(5)).update(question="Fixed?"),
        w.adjudication["corrections"].update({item(5): ""})), f"{item(5)}: a correction without"),
    "a dropped id still labelled": (lambda w: w.adjudication["dropped_before_l"].append(item(5)),
                                    "dropped 1: still an item of the first labels"),
    "a dropped id twice": (lambda w: w.adjudication["dropped_before_l"].extend(
        [item(90), item(90)]), "dropped 2: listed twice"),
    "a dropped id of no set": (lambda w: w.adjudication["dropped_before_l"].append("SENTINEL-X"),
                               "dropped 1: not an id of this set"),
}  # fmt: skip


@pytest.mark.parametrize("defect", ADJUDICATION)
def test_each_adjudication_defect_is_reported(world: World, run: Run, defect: str) -> None:
    change, line = ADJUDICATION[defect]
    change(world)
    code, out = run("final")
    assert code == 1, out
    assert line in out


def test_a_correction_that_keeps_the_id_is_accepted(world: World, run: Run) -> None:
    row(world.current, item(5))["question"] = "SENTINEL-QUESTION corrected?"
    world.adjudication["corrections"][item(5)] = "SENTINEL-REASON spelling"
    assert run("final")[0] == 0


@pytest.mark.parametrize("who", [1, 2])
@pytest.mark.parametrize("assessment", ["unsupported", "undecided"])
def test_either_adjudicators_unsupported_or_undecided_part_excludes(
    world: World, run: Run, who: int, assessment: str
) -> None:
    adj(world, 3, who)["parts"].append(part(assessment))
    code, out = run("final")  # recorded as labelled, and still in the set file
    assert code == 1 and f"{item(3)}: recorded labelled, derived excluded" in out
    world.exclude(3)
    code, out = run("final")
    assert code == 0 and f"excluded (2): {item(2)}, {item(3)}" in out


@pytest.mark.parametrize("who", [1, 2])
def test_an_undecided_ruling_excludes(world: World, run: Run, who: int) -> None:
    adj(world, 4, who)["chunks"][C3] = rejects("undecided")
    assert f"{item(4)}: recorded labelled, derived excluded" in run("final")[1]
    world.exclude(4)
    assert run("final")[0] == 0


def test_two_undecided_rulings_exclude(world: World, run: Run) -> None:
    for who in (1, 2):
        adj(world, 4, who)["chunks"][C3] = rejects("undecided")
    assert f"{item(4)}: recorded labelled, derived excluded" in run("final")[1]


def test_an_item_with_no_chunk_left_is_excluded(world: World, run: Run) -> None:
    # The passes chose different chunks, and both adjudicators reject both.
    row(world.relabel, blind(1))["gold_chunk_ids"] = [C3]
    row(world.b, blind(1))["documents"] = documents([C3])
    row(world.first, item(1))["gold_chunk_ids"] = [C1]
    row(world.a, item(1))["documents"] = documents([C1])
    for who in (1, 2):
        adj(world, 1, who).update(
            parts=[part("unsupported")], chunks={C1: rejects(), C3: rejects()}
        )
    assert f"{item(1)}: recorded labelled, derived excluded" in run("final")[1]
    world.exclude(1)
    assert run("final")[0] == 0


def test_no_chunk_left_excludes_whatever_the_parts_say() -> None:
    first, second = {"i": {"x"}}, {"i": {"y"}}
    none = {"i": ("no_support", "no_support")}
    assert evidence.derive(first, second, {"i": {"x": none["i"], "y": none["i"]}}, set()) == {
        "i": None
    }


@pytest.mark.parametrize("recorded", ["labelled", "excluded"])
def test_a_wrong_outcome_fails_even_when_the_set_file_agrees_with_it(
    world: World, run: Run, recorded: str
) -> None:
    if recorded == "excluded":
        world.exclude(3)  # nothing excludes item 3
        want = f"{item(3)}: recorded excluded, derived labelled"
    else:
        row(world.adjudication, item(2)).update(outcome="labelled", reason=None)
        world.current["questions"].append(row(world.first, item(2)))
        want = f"{item(2)}: recorded labelled, derived excluded"
    code, out = run("final")
    assert code == 1 and want in out


def test_the_flag_sends_identical_labels_to_adjudication_and_leaves_s9_alone(
    world: World, run: Run
) -> None:
    def agreed() -> sets.Agreement:
        world.write("omission")
        read = {f: yaml.safe_load((world.repo / ANN / f).read_text()) for f in
                ("relabel.yaml", "mapping.yaml")}  # fmt: skip
        return sets.relabel_agreement(
            world.repo, NAME, world.repo / SET_FILE, read["relabel.yaml"], read["mapping.yaml"]
        )

    flagged, (_, listed) = agreed(), run("omission")
    row(world.b, blind(3))["unsupported_part"] = False
    assert agreed() == flagged
    assert item(3) in listed and item(3) not in run("omission")[1]


@pytest.mark.parametrize(
    ("dropped", "excluded", "code"),
    [(4, 0, 0), (0, 4, 0), (1, 3, 0), (2, 2, 0), (2, 3, 1), (5, 0, 1), (0, 5, 1)],
)
def test_drops_and_exclusions_share_one_limit_of_four(
    world: World, run: Run, dropped: int, excluded: int, code: int
) -> None:
    world.adjudication["dropped_before_l"] = [item(90 + n) for n in range(dropped)]
    if excluded == 0:
        adj(world, 2, 2)["chunks"][C2] = supports(C2)
        row(world.adjudication, item(2)).update(outcome="labelled", reason=None)
        world.current["questions"].append(row(world.first, item(2)))
    for n in range(10, 9 + excluded):  # beside item 2
        row(world.b, blind(n))["unsupported_part"] = True
        world.adjudication["items"].append(
            world.ruling(n, ruled() | {"parts": [part("unsupported")]}, ruled(), "excluded")
        )
        world.exclude(n)
    got, out = run("final")
    assert got == code, out
    assert ("not at most 4" in out) == bool(code)


# --- stage B's isolation from pass A and the mapping ---------------------------------------------
def test_stage_b_never_touches_pass_a_or_the_mapping(
    world: World, run: Run, monkeypatch: pytest.MonkeyPatch
) -> None:
    others = {"questions.yaml", "evidence-a.yaml", "first-labels.yaml", "mapping.yaml",
              "omission-check.yaml", "adjudication.yaml"}  # fmt: skip
    world.skip = others
    absent = run("B")
    world.skip = set()
    world.raw = dict.fromkeys(others, "\tnot: [yaml")
    opened: list[str] = []
    real = Path.open

    def spy(self: Path, *args: Any, **kwargs: Any) -> Any:
        opened.append(self.name)
        return real(self, *args, **kwargs)

    world.write("B")
    world._put(f"{ANN}/first-labels.yaml", "")
    monkeypatch.setattr(Path, "open", spy)
    present = run("B", write=False)
    results = [(c, [x for x in out.splitlines() if not x.startswith("{")]) for c, out in
               (absent, present)]  # fmt: skip
    assert results[0] == results[1] and absent[0] == 0  # the log lines differ in their time only
    assert "evidence-b.yaml" in opened and not others & set(opened)


# --- refusals ------------------------------------------------------------------------------------
def test_unanswerable_waits_for_plan_b(run: Run) -> None:
    code, out = run("A", name="unanswerable")
    assert code == 2 and "apply to the retrieval sets only" in out
    assert "needs Plan B implemented and approved before S4" in out


@pytest.mark.parametrize(("stage", "file"), [(s, f) for s, files in READ.items() for f in files])
def test_a_missing_file_is_refused(world: World, run: Run, stage: str, file: str) -> None:
    world.skip = {file}
    code, out = run(stage)
    assert code == 2 and f"{file}: cannot read" in out


@pytest.mark.parametrize(
    ("stage", "change", "line"),
    [
        ("A", lambda w: w.a.update(set="retrieval-product"), "evidence-a.yaml: for another set"),
        ("A", lambda w: w.a.update(stage="B"), "evidence-a.yaml: for another stage"),
        ("A", lambda w: w.first.update(collection="product"), "questions.yaml: for another set"),
        ("A", lambda w: _duplicate(w.first["questions"]), "questions.yaml: an id is used twice"),
        ("B", lambda w: w.relabel.update(set="retrieval-product"), "relabel.yaml: for another set"),
        ("B", lambda w: _duplicate(w.relabel["items"]), "relabel.yaml: an id is used twice"),
        ("omission", lambda w: w.mapping.update(set="x"), "mapping.yaml: for another set"),
        ("final", lambda w: w.adjudication.update(set="x"), "adjudication.yaml: for another set"),
        ("A", lambda w: w.a.update(version="v2"), "evidence-a.yaml: version"),
        ("final", lambda w: w.adjudication.update(exception="x"), "adjudication.yaml: "),  # PD-6
    ],
)
def test_a_file_for_something_else_is_refused(
    world: World, run: Run, stage: str, change: Change, line: str
) -> None:
    change(world)
    code, out = run(stage)
    assert code == 2 and line in out


def test_a_file_that_is_not_utf_8_is_refused_without_quoting_it(world: World, run: Run) -> None:
    world.write("A")
    (world.repo / ANN / "evidence-a.yaml").write_bytes(b"SENTINEL \xff")
    code, out = run("A", write=False)
    assert code == 2 and "evidence-a.yaml: not UTF-8" in out and "SENTINEL" not in out


@pytest.mark.parametrize("text", ["a: 1\na: 2\n", "a: {b: 1, b: 2}\n", '"a": 1\na: 2\n'])
def test_a_key_used_twice_is_refused_not_overwritten(text: str) -> None:
    with pytest.raises(evidence.EvidenceError, match="a key is used twice"):
        evidence.load_yaml(text)


@pytest.mark.parametrize("file", ["evidence-a.yaml", "review-manifest.yaml"])
@pytest.mark.parametrize("value", ["!!bool sentinel text", '!!int ""', "!!timestamp sentinel text"])
def test_a_value_its_yaml_tag_cannot_hold_is_refused_not_a_traceback(
    world: World, run: Run, monkeypatch: pytest.MonkeyPatch, file: str, value: str
) -> None:
    # PyYAML raises KeyError (quoting the value), IndexError and AttributeError for these.
    monkeypatch.setenv("SS_LOG_LEVEL", "DEBUG")  # the logs go to stdout, so `out` holds them
    world.raw = {file: f"sentinel-key: sentinel question\nother: {value}\n"}
    code, out = run("A")
    reason = "malformed YAML" if file == "evidence-a.yaml" else "not a valid review manifest"
    assert code == 2 and f"refused: {file}: {reason}\n" in out
    assert "Traceback" not in out and "sentinel" not in out.lower()


# --- no leakage ----------------------------------------------------------------------------------
def _schema_error_under_a_chunk_key(w: World) -> None:
    adj(w, 1)["chunks"][C2]["ruling"] = "SENTINEL-RULING"


LEAKS: dict[str, tuple[str, Change, int, str]] = {
    **{f"clean {s}": (s, lambda w: None, 0, "PASS") for s in STAGES},
    **{f"evidence: {d}": (s, c, 1, line) for d, (s, c, line) in EVIDENCE.items()},
    **{f"adjudication: {d}": ("final", c, 1, line) for d, (c, line) in ADJUDICATION.items()},
    **{f"export: {d}": ("A", c, 2, line) for d, (c, line) in EXPORT.items()},
    "malformed YAML": ("A", lambda w: w.raw.update({"evidence-a.yaml": "x: [SENTINEL-RAW\ny: }"}),
                       2, "evidence-a.yaml: malformed YAML"),
    "a malformed relabel": ("B", lambda w: w.raw.update({"relabel.yaml": "x: [SENTINEL-RAW\ny: }"}),
                            2, "relabel.yaml: malformed YAML"),
    "a malformed export": ("A", lambda w: w.raw.update({"chunks.json": '{"SENTINEL-RAW": '}),
                           2, "chunks.json: malformed JSON"),
    "a key twice": ("A", lambda w: w.raw.update(
        {"evidence-a.yaml": "SENTINEL-KEY: 1\nSENTINEL-KEY: 2"}), 2, "a key is used twice"),
    "a schema error under a chunk id": ("final", _schema_error_under_a_chunk_key, 2,
        "adjudication.yaml: items.0.adjudicator_1.chunks.?.ruling: "),
    "a schema error under a document id": ("A", lambda w: docs(w.a, item(1))[DOCS[0]].update(
        decision="SENTINEL-D"), 2, "evidence-a.yaml: items.0.documents.?.decision: "),
    "an unknown field": ("A", lambda w: row(w.a, item(1)).update({"SENTINEL-FIELD": "x"}), 2,
                         "evidence-a.yaml: items.0.?: "),
    "an unknown field in the set file": ("A", lambda w: row(w.first, item(1)).update(
        {"SENTINEL-FIELD": "x"}), 2, "questions.yaml: questions.0.?: "),
    "a bad blind id": ("omission", lambda w: w.mapping["ids"].update({"SENTINEL-B": item(1)}), 2,
                       "mapping.yaml: ids.?"),
    "a bad item id in the set file": ("A", lambda w: row(w.first, item(1)).update(id="SENTINEL-I"),
                                      2, "questions.yaml: item 1: not an id of this set"),
    "a relabel not filled in": ("B", lambda w: row(w.relabel, blind(1)).update(
        gold_chunk_ids=None), 2, "gold_chunk_ids: "),
    "a bad manifest": ("A", lambda w: _duplicate(w.manifest["documents"]), 2,
                       "review-manifest.yaml: not a valid review manifest"),
}  # fmt: skip


@pytest.mark.parametrize("case", LEAKS)
def test_no_question_quote_chunk_document_or_reason_is_ever_shown(
    world: World, run: Run, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    stage, change, code, line = LEAKS[case]
    # configure_logging sends every record to stdout, so `out` holds the DEBUG logs too.
    monkeypatch.setenv("SS_LOG_LEVEL", "DEBUG")
    change(world)
    world.write(stage)
    planted = "".join(p.read_text() for p in world.repo.rglob("*") if p.is_file())
    assert "SENTINEL" in planted and C1 in planted and QUOTES[0] in planted
    got, out = run(stage, write=False)
    assert (got, line in out) == (code, True), out  # it ran, and reached the planted case
    assert code == 2 or re.search(rf'^{{.*"msg": ?"evidence {NAME} {stage}: ', out, re.MULTILINE)
    secrets = ["SENTINEL", *QUOTES, *DOCS, C1, C2, C3, *(c.rsplit(":", 1)[1] for c in (C1, C2, C3))]
    assert [s for s in secrets if s in re.sub(r"\b[0-9a-f]{64}\b", "", out)] == []


# --- against the committed tree: rule ids and the approved documents, never a label --------------
@pytest.mark.parametrize("name", [n for n, k in sets.KINDS.items() if k == "retrieval"])
def test_each_guideline_yields_its_rules_and_the_manifest_its_snapshot(name: str) -> None:
    text = (sets.REPO / f"content/eval/annotation/{name}/v1/guideline.md").read_text()
    prefix = sets.PREFIX[name].upper()
    assert {f"{prefix}-P{n}" for n in range(1, 9)} <= evidence.rule_ids(text, prefix)
    path = sets.REPO / "content/seed/kb/review-manifest.yaml"
    assert evidence.load_yaml(path.read_text())  # no key used twice
    assert name.removeprefix("retrieval-") in load_manifest(path).snapshots
