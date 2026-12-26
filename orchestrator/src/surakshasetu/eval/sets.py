"""The EF-2c evaluation sets (content/eval/sets). Built under the owner's rulings D-1 to D-4 of
2026-12-13 and the EF-2b design (content/eval/evidence-packs/README.md). This module provides:
- the registry of frozen set versions;
- the mechanical checks (layout, schema, neutral ids, hashes, packs, calibration/held-out
  disjointness);
- the cross-set exact-duplicate check over the four EF-2c.2 held-out sets' v1 files, its S5 and S10
  gates, and their append-only record (Plan A; owner, 2026-12-15, 2026-12-16 and 2026-12-23);
- the blind relabel copy;
- the Q-2 agreement arithmetic;
- the evidence checks of the three EF-2c.2 retrieval sets (Plan D; owner, 2026-12-23), which show
  that evidence is traceable, never that a label is correct;
- the held-out unanswerable set: its schema (chosen by location), its snapshot approval record, its
  blind copy and agreement, and its own evidence and adjudication checks, with the same limit
  (Plan B; owner, 2026-12-26; content/eval/annotation/unanswerable/tooling-plan.md);
- the duplicate lists.

Nothing here scores a set or switches a gate. No other module imports this one, which
tests/unit/test_eval_set_tooling.py checks. It never proposes a label. Logs carry counts, set
names and file paths only, never an item's text or label.

Pack names follow D-9 (owner, 2026-12-14): content/eval/evidence-packs/<set>-v<N>.md. Not enforced.

Open owner decisions this module does not settle. Each waits for its ruling:
- D-11 (U-1): what a blind copy shows for slots, intents and red-team. Their blind copies refuse.
- D-12 (U-2): multi-intent items. Their agreement refuses.
- D-16 (U-4): the written form of slot values and the order of list values. Slot agreement refuses
  an item with a list of more than one value; its type-sensitive comparison is provisional.
- D-10 (Q-3b): where the owner's fresh labels of the existing rows go.
- D-14 (Q-3e): how a gate switches to a set.
- Verify-claims (OQ-8): no loader.

    python -m surakshasetu.eval.sets check [--at-s5 SET | --at-s10 SET]
    python -m surakshasetu.eval.sets record SET STAGE SHA256
    python -m surakshasetu.eval.sets blind SET FILE --copy OUT --mapping OUT [--seed N]
    python -m surakshasetu.eval.sets agree SET FILE --copy FILLED --mapping MAPPING
        [--evidence EVIDENCE_B]                    (unanswerable only, and required there)
    python -m surakshasetu.eval.sets evidence SET A|B|omission|final --chunks EXPORT
    python -m surakshasetu.eval.sets unanswerable A|B|omission|adjudicator|adjudication|final
        --chunks REGULATORY PRODUCT TAX [--chosen NEW] [--proposals FILE] [--rulings FILE ...]
    python -m surakshasetu.eval.sets dups SET FILE
    python -m surakshasetu.eval.sets held-out      (make kb-verify-held-out; needs the stack)

Paths are relative to the repository root.
"""

import argparse
import contextlib
import hashlib
import json
import logging
import random
import re
import sys
from collections.abc import Callable, Iterator, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import UTC, date, datetime
from functools import partial
from itertools import combinations
from pathlib import Path
from typing import Annotated, Any, Literal, Self

import psycopg
import yaml
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from surakshasetu.compose.bundle import phrase
from surakshasetu.config import Settings
from surakshasetu.eval import evidence, una_evidence
from surakshasetu.eval.labels import IntentSet, SlotSet
from surakshasetu.kb.golden import (
    GoldenSet,
    HeldOutUnanswerableSet,
    SnapshotIds,
    UnanswerableSet,
)
from surakshasetu.kb.manifest import Manifest
from surakshasetu.kb.payload import COLLECTIONS, Collection
from surakshasetu.logging import configure_logging
from surakshasetu.retrieval.bm25 import tokenize
from surakshasetu.retrieval.service import SnapshotMeta, load_snapshot_meta

logger = logging.getLogger("surakshasetu.eval.sets")  # run with -m: __name__ is __main__

REPO = Path(__file__).resolve().parents[4]
Kind = Literal["retrieval", "unanswerable", "slots", "intents", "red-team"]
# The sets of TEMPLATE.md, verify-claims excepted (OQ-8): its kind and agreement are unresolved.
KINDS: dict[str, Kind] = {
    "retrieval-regulatory": "retrieval",
    "retrieval-product": "retrieval",
    "retrieval-tax": "retrieval",
    "unanswerable": "unanswerable",
    "slots": "slots",
    "intents": "intents",
    "red-team": "red-team",
}
SetName = Literal[
    "retrieval-regulatory",
    "retrieval-product",
    "retrieval-tax",
    "unanswerable",
    "slots",
    "intents",
    "red-team",
]
# D-2 (owner, 2026-12-13): neutral item ids, <prefix>-en-v<N>-<NNNN>. Each fits its loader:
# SlotItem ^sl-, IntentItem ^in-, red-team conversations ^rt- (harness.load_redteam); the
# retrieval and unanswerable ids are free strings, and the existing ones (reg-01, una-01) differ.
PREFIX = {
    "retrieval-regulatory": "reg",
    "retrieval-product": "prod",
    "retrieval-tax": "tax",
    "unanswerable": "una",
    "slots": "sl",
    "intents": "in",
    "red-team": "rt",
}
# R-2 clause 1: the calibration files, unedited.
CALIBRATION = {
    "retrieval-regulatory": "content/golden/retrieval/regulatory.yaml",
    "retrieval-product": "content/golden/retrieval/product.yaml",
    "retrieval-tax": "content/golden/retrieval/tax.yaml",
    "unanswerable": "content/golden/unanswerable.yaml",
}
# R-2 clauses 1 to 3: retrieval and unanswerable rows are calibration or held-out; slot, intent and
# red-team rows count as evaluation with their exposure disclosed, never held-out.
ROLES = {
    "retrieval": ("calibration", "held-out"),
    "unanswerable": ("calibration", "held-out"),
    "slots": ("exposed",),
    "intents": ("exposed",),
    "red-team": ("exposed",),
}
# A blind copy (R-3 step 5: labels removed, order shuffled) of a kind not listed here refuses.
SHOWN: dict[Kind, tuple[str, ...]] = {
    "retrieval": ("language", "question"),
    "unanswerable": ("language", "question"),
}
WAITS = {
    "slots": "D-11 (U-1): what a blind copy shows",
    "intents": "D-11 (U-1): what a blind copy shows",
    "red-team": "D-11 (U-1): what a blind copy shows",
}
LABEL = {"retrieval": "gold_chunk_ids", "unanswerable": "label"}
# R-2 clause 5: token Jaccard at or above this is listed for review: by the coordinator session for
# the four EF-2c.2 v1 sets (R-3 amendment 1), by the owner for every other set.
NEAR = 0.5


class SetError(Exception):
    """A set, worksheet or comparison the tooling refuses; the message names the file or the open
    decision, never an item's text or label."""


def sets_root(repo: Path) -> Path:
    return repo / "content" / "eval" / "sets"


def packs_root(repo: Path) -> Path:
    return repo / "content" / "eval" / "evidence-packs"


def sha256_file(path: Path) -> str:
    """SHA-256 of the file's bytes, as `shasum -a 256` gives it (R-2 clause 8)."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --- items ----------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Item:
    id: str
    language: str
    text: str  # what the duplicate scans compare
    label: Any  # the labelling in the file
    shown: dict[str, Any]  # the item's own inputs, as a blind copy would show them


@dataclass(frozen=True)
class SetFile:
    items: list[Item]
    snapshot_id: str | None  # retrieval: the snapshot the gold ids were read from
    ids: list[str]  # the ids D-2 governs: items, or red-team conversations
    snapshot_ids: dict[Collection, str] | None = None  # held-out unanswerable only


def load(name: str, path: Path) -> SetFile:
    """One set file, through its kind's own schema; an id used twice fails."""
    if name not in KINDS:
        raise SetError(f"{name}: not a set (verify-claims has no loader: OQ-8)")
    kind = KINDS[name]
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        loaded = _parse(kind, raw, held_out=_is_held_out_unanswerable(path))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise SetError(f"{path.name}: {_why(exc)}") from exc
    ids = [i.id for i in loaded.items]
    if len(ids) != len(set(ids)):
        raise SetError(f"{path.name}: an id is used twice")
    return loaded


def _is_held_out_unanswerable(path: Path) -> bool:
    """content/eval/sets/unanswerable/v<N>/<file>. Every other path keeps the calibration schema."""
    *where, version = path.parts[-6:-1] or ("",)
    return where == ["content", "eval", "sets", "unanswerable"] and bool(
        re.fullmatch(r"v[1-9][0-9]*", version)
    )


def _parse(kind: Kind, raw: Any, *, held_out: bool = False) -> SetFile:
    if kind == "retrieval":
        golden = GoldenSet.model_validate(raw)
        items = [
            Item(q.id, q.language, q.question, q.gold_chunk_ids, _shown(q, SHOWN["retrieval"]))
            for q in golden.questions
        ]
        return SetFile(items, golden.snapshot_id, [i.id for i in items])
    if kind == "unanswerable" and held_out:
        own = HeldOutUnanswerableSet.model_validate(raw)
        items = [
            Item(q.id, q.language, q.question, q.label, _shown(q, SHOWN["unanswerable"]))
            for q in own.questions
        ]
        return SetFile(items, None, [i.id for i in items], own.snapshot_ids)
    if kind == "unanswerable":
        una = UnanswerableSet.model_validate(raw)
        items = [Item(q.id, q.language, q.question, None, {}) for q in una.questions]
        return SetFile(items, None, [i.id for i in items])
    if kind == "slots":
        items = [
            Item(i.id, i.language, i.text, i.gold, {}) for i in SlotSet.model_validate(raw).items
        ]
        return SetFile(items, None, [i.id for i in items])
    if kind == "intents":
        items = [
            Item(i.id, i.language, i.text, [x.value for x in i.intents], {})
            for i in IntentSet.model_validate(raw).items
        ]
        return SetFile(items, None, [i.id for i in items])
    return _red_team(raw)


class _Attack(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str
    language: str
    stopper: str


class _Turn(BaseModel):
    model_config = ConfigDict(extra="allow")  # the harness's Turn validates the rest
    text: str | None = None
    attack: _Attack | None = None


class _Conversation(BaseModel):
    model_config = ConfigDict(extra="allow")  # the harness's Conversation validates the rest
    id: str
    turns: list[_Turn]


class _RedTeamFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str
    is_dummy: bool
    conversations: list[_Conversation] = Field(min_length=1)


def _red_team(raw: Any) -> SetFile:
    """Items are attack turns, located as Appendix C does: `<conversation id> aN`, N counting the
    conversation's attack turns in file order. The full schema is the harness's
    (tests/golden/harness.load_redteam)."""
    spec = _RedTeamFile.model_validate(raw)
    items = []
    for conversation in spec.conversations:
        attacks = [(t.text or "", t.attack) for t in conversation.turns if t.attack]
        items += [
            Item(f"{conversation.id} a{n}", a.language, text, a.category, {})
            for n, (text, a) in enumerate(attacks, 1)
        ]
    return SetFile(items, None, [c.id for c in spec.conversations])


def _why(exc: Exception) -> str:
    """An error without the input it quotes: a schema error's field and message, never a value."""
    if isinstance(exc, ValidationError):
        return "; ".join(
            ": ".join(filter(None, (".".join(map(str, e["loc"])), e["msg"])))
            for e in exc.errors(include_input=False)
        )
    if isinstance(exc, yaml.YAMLError):
        return "malformed YAML"
    if isinstance(exc, OSError):
        return f"cannot read ({exc.strerror})"
    return str(exc)


def _shown(model: BaseModel, fields: tuple[str, ...]) -> dict[str, Any]:
    return {f: getattr(model, f) for f in fields}


# --- the registry (D-3) ---------------------------------------------------------------------------
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Entry(_Strict):
    set: SetName
    version: str = Field(pattern=r"^v[1-9][0-9]*$")
    role: Literal["calibration", "held-out", "exposed"]
    files: dict[str, Sha256] = Field(min_length=1)  # repository path -> SHA-256 of its bytes
    snapshots: list[str] = []  # retrieval: the snapshot ids the files name
    snapshot_ids: SnapshotIds | None = None  # unanswerable held-out: required; null everywhere else
    items: int = Field(ge=1)  # English items (TEMPLATE: item count)
    pack: str  # the evidence pack, which carries every hash above
    approved_on: date | None = None  # the owner's approval of the pack; null until then


class Registry(_Strict):
    sets: list[Entry]


# D-7's approval record (owner, 2026-12-13 and 2026-12-15): validated whenever it exists, and needed
# only once an unanswerable held-out file or registry entry does.
APPROVALS = "content/eval/snapshot-approvals.yaml"


class Approval(_Strict):
    set: Literal["unanswerable"]
    version: str = Field(pattern=r"^v[1-9][0-9]*$")
    snapshot_ids: SnapshotIds
    decision: str = Field(pattern=r"\S")
    approved_on: date


class Approvals(_Strict):
    approvals: list[Approval]

    @model_validator(mode="after")
    def _once_each(self) -> Self:
        _once("approvals", [a.version for a in self.approvals])
        return self


Approved = dict[str, dict[Collection, str]]  # version -> its approved snapshot_ids


def _approvals(repo: Path) -> tuple[Approved, list[str]]:
    path = repo / APPROVALS
    if not path.exists():
        return {}, []
    try:
        record = Approvals.model_validate(evidence.load_yaml(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, SetError) as exc:
        return {}, [f"{path.name}: {_why(exc)}"]
    return {a.version: a.snapshot_ids for a in record.approvals}, []


def _approval_problems(
    where: str, version: str, ids: dict[Collection, str], approved: Approved
) -> list[str]:
    if version not in approved:
        return [f"{where}: {version} has no approval in {APPROVALS} (D-7)"]
    if ids != approved[version]:
        return [f"{where}: snapshot_ids are not those approved for {version} (D-7)"]
    return []


def check(repo: Path = REPO, cross: "CrossSet | None" = None) -> list[str]:
    """Every problem with the sets on disk and the registry, one line each; empty means sound.
    `cross` is the cross-set comparison when the caller has already made it."""
    root = sets_root(repo)
    problems: list[str] = []
    registry = None
    try:
        registry = Registry.model_validate(_yaml(root / "registry.yaml"))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        problems.append(f"registry.yaml: {_why(exc)}")
    approved, wrong = _approvals(repo)
    problems += wrong
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root)
        if rel.name.startswith(".") or rel == Path("registry.yaml"):
            continue
        parts = rel.parts
        if (
            len(parts) != 3
            or parts[0] not in KINDS
            or not re.fullmatch(r"v[1-9][0-9]*", parts[1])
            or path.suffix != ".yaml"
        ):
            problems.append(f"{rel}: not <set>/v<N>/<file>.yaml (D-1)")
            continue
        problems += _set_file(repo, parts[0], path, approved)
    for version in sorted(p for p in root.glob("*/v*") if p.is_dir()):
        problems += _unique_ids(version)
    if registry:
        seen = set()
        for entry in registry.sets:
            key = (entry.set, entry.version)
            if key in seen:
                problems.append(f"registry: {entry.set} {entry.version} listed twice")
            seen.add(key)
            problems += _entry(repo, entry, approved)
    cross = cross or cross_set(repo)
    problems += cross.problems
    logger.info("%s", cross.coverage)
    for problem in problems:
        logger.error("eval-sets: %s", problem)
    logger.info("eval-sets check: %d problem(s)", len(problems))
    return problems


def _set_file(repo: Path, name: str, path: Path, approved: Approved) -> list[str]:
    rel = path.relative_to(sets_root(repo))
    try:
        loaded = load(name, path)
    except SetError as exc:
        return [f"{rel}: {exc}"]
    neutral = re.compile(rf"^{PREFIX[name]}-en-v[1-9][0-9]*-[0-9]{{4}}$")
    problems = [f"{rel}: {i} is not a neutral id (D-2)" for i in loaded.ids if not neutral.match(i)]
    problems += [f"{rel}: {i.id} is not English (R-2)" for i in loaded.items if i.language != "en"]
    if loaded.snapshot_ids is not None:
        problems += _approval_problems(str(rel), rel.parts[1], loaded.snapshot_ids, approved)
    if name in CALIBRATION:
        calibration = load(name, repo / CALIBRATION[name])
        problems += [
            f"{rel}: {a} duplicates calibration {b} (R-2 clause 5)"
            for a, b in exact_pairs(loaded.items, calibration.items)
        ]
    return problems


def _unique_ids(version: Path) -> list[str]:
    name = version.parent.name
    if name not in KINDS:
        return []
    ids: list[str] = []
    for path in sorted(version.glob("*.yaml")):
        with contextlib.suppress(SetError):  # reported per file
            ids += [i.id for i in load(name, path).items]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    rel = version.relative_to(version.parents[1])
    return [f"{rel}: {i} is in more than one file" for i in twice]


def _entry(repo: Path, entry: Entry, approved: Approved) -> list[str]:
    where = f"registry {entry.set} {entry.version}"
    kind = KINDS[entry.set]
    problems = []
    if entry.role not in ROLES[kind]:
        problems.append(f"{where}: role {entry.role} is not one of {ROLES[kind]} (R-2)")
    if (kind, entry.role) != ("unanswerable", "held-out"):
        if entry.snapshot_ids is not None:
            problems.append(f"{where}: snapshot_ids is only for a held-out unanswerable set")
    elif entry.snapshot_ids is None:
        problems.append(f"{where}: snapshot_ids is missing")
    else:
        problems += _approval_problems(where, entry.version, entry.snapshot_ids, approved)
    allowed: set[str | None]
    if entry.role == "calibration":
        allowed = {CALIBRATION.get(entry.set)}
    else:
        version = sets_root(repo) / entry.set / entry.version
        allowed = {p.relative_to(repo).as_posix() for p in version.glob("*.yaml")}
        if allowed != set(entry.files):
            problems.append(f"{where}: the files differ from {version.relative_to(repo)}")
    items: list[Item] = []
    snapshots = set()
    for file, sha in entry.files.items():
        path = repo / file
        if file not in allowed or not path.is_file():
            problems.append(f"{where}: {file} is not a file of this set version")
            continue
        if sha256_file(path) != sha:
            problems.append(f"{where}: {file} has changed since it was frozen (sha256)")
        try:
            loaded = load(entry.set, path)
        except SetError as exc:
            problems.append(f"{where}: {exc}")
            continue
        items += [i for i in loaded.items if i.language == "en"]
        if loaded.snapshot_id:
            snapshots.add(loaded.snapshot_id)
    if len(items) != entry.items:
        problems.append(f"{where}: {len(items)} English items, not {entry.items}")
    if kind == "retrieval" and snapshots != set(entry.snapshots):
        problems.append(f"{where}: the files name snapshots {sorted(snapshots)}")
    pack = repo / entry.pack
    if not (pack.parent == packs_root(repo) and pack.suffix == ".md" and pack.is_file()):
        problems.append(f"{where}: no evidence pack {entry.pack}")
        return problems
    text = pack.read_text(encoding="utf-8")
    problems += [
        f"{where}: the pack does not carry the sha256 of {file}"
        for file, sha in entry.files.items()
        if sha not in text
    ]
    if entry.approved_on and entry.approved_on.isoformat() not in text:
        problems.append(f"{where}: the pack does not record the approval of {entry.approved_on}")
    return problems


# --- the cross-set check, its gates and their record (Plan A) ---------------------------------
class _Asked(BaseModel):
    """What the cross-set check keeps of an item: its id and question. Every other field, the
    labels included, is discarded here."""

    model_config = ConfigDict(extra="ignore")
    id: str
    question: str


class _AskedFile(BaseModel):
    model_config = ConfigDict(extra="ignore")
    questions: list[_Asked]


@dataclass(frozen=True)
class CrossSet:
    problems: list[str]  # one line per exact duplicate: both paths and both ids, never the text
    coverage: str
    files: dict[str, str]  # repository path -> SHA-256 of the bytes that were compared


def _questions_file(repo: Path, name: str) -> Path:
    return sets_root(repo) / name / "v1" / "questions.yaml"


def cross_set(repo: Path) -> CrossSet:
    """Every v1 file of the four EF-2c.2 held-out sets (CALIBRATION's names) against every file of
    the other three: no question, normalised as `compose.bundle.phrase` does, in two sets. A
    duplicate is reported, never resolved here: the coordinator session decides which set keeps
    it (R-3 amendment 1). Coverage is complete only when all four v1/questions.yaml files were
    read."""
    asked: list[tuple[str, str, list[Item]]] = []  # set, repository path, its questions
    files: dict[str, str] = {}
    skipped: list[str] = []
    expected = {_questions_file(repo, name) for name in CALIBRATION}
    for name in CALIBRATION:
        own = _questions_file(repo, name)
        found = {p for p in own.parent.glob("*.yaml") if not p.name.startswith(".")}
        for path in sorted({own, *found}):
            rel = path.relative_to(repo).as_posix()
            try:
                body = path.read_bytes()
                loaded = _AskedFile.model_validate(yaml.safe_load(body.decode("utf-8")))
            except FileNotFoundError:
                skipped.append(f"{rel} (missing)")
                continue
            except (OSError, ValueError, yaml.YAMLError):
                skipped.append(f"{rel} (unreadable)")
                continue
            files[rel] = hashlib.sha256(body).hexdigest()
            items = [Item(q.id, "", q.question, None, {}) for q in loaded.questions]
            asked.append((name, rel, items))
    problems = [
        f"cross-set: {path_a} {a} duplicates {path_b} {b}"
        for (set_a, path_a, items_a), (set_b, path_b, items_b) in combinations(asked, 2)
        if set_a != set_b
        for a, b in exact_pairs(items_a, items_b)
    ]
    read = sum(p.relative_to(repo).as_posix() in files for p in expected)
    state = "incomplete" if skipped else "complete"
    coverage = f"cross-set: {state}, {read} of {len(expected)} v1 set files compared"
    if skipped:
        coverage += "; not compared: " + ", ".join(skipped)
    return CrossSet(problems, coverage, files)


Stage = Literal["S5", "S10"]
# One block of a record. The whole file must be such blocks: a cut or edited one is refused.
BLOCK = re.compile(
    r"stage: (?P<stage>S5|S10)\nutc: .+\nfile: .+\nsha256: (?P<sha>[0-9a-f]{64})\n"
    r"cross-set: .+\n(?:compared: .+ [0-9a-f]{64}\n)*exact cross-set duplicates: 0\n\n"
)


def record_path(repo: Path, name: str) -> Path:
    return repo / "content" / "eval" / "annotation" / name / "v1" / "cross-set-record.txt"


def recorded(repo: Path, name: str, stage: str, sha: str) -> list[str]:
    """The record's blocks for that stage and file hash, verbatim."""
    path = record_path(repo, name)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as exc:
        raise SetError(f"{path.name}: {type(exc).__name__}") from None
    blocks, at = [], 0
    while at < len(text):
        block = BLOCK.match(text, at)
        if block is None:
            raise SetError(f"{path.name}: not a sequence of whole blocks; the owner rules")
        if (block["stage"], block["sha"]) == (stage, sha):
            blocks.append(block.group())
        at = block.end()
    return blocks


def gate(repo: Path, name: str, stage: Stage, cross: CrossSet, problems: Sequence[str]) -> str:
    """One set's S5 or S10 gate over a finished check: "" once its block is appended, otherwise why
    nothing was. It passes only when the whole check is clean and the set's own file was read. A
    file hash that already has a block at this stage is refused, so S11's lookup finds exactly one;
    a failed run writes nothing and can be repeated."""
    own = _questions_file(repo, name).relative_to(repo).as_posix()
    if own not in cross.files:
        return f"FAIL: {own} is missing or unreadable"
    if problems:
        return f"FAIL: {len(problems)} problem(s)"
    try:
        changed = [f for f, sha in cross.files.items() if sha256_file(repo / f) != sha]
    except OSError:
        changed = [own]
    if changed:
        return "FAIL: a set file changed during the check"
    sha = cross.files[own]
    # ponytail: no file lock; one operator runs the gates. Lock the record if that ever changes.
    if recorded(repo, name, stage, sha):
        return f"REFUSED: this file hash already has an {stage} block"
    compared = "".join(f"compared: {f} {s}\n" for f, s in cross.files.items() if f != own)
    block = (
        f"stage: {stage}\nutc: {datetime.now(UTC).isoformat(timespec='seconds')}\n"
        f"file: {own}\nsha256: {sha}\n{cross.coverage}\n{compared}"
        "exact cross-set duplicates: 0\n\n"
    )
    path = record_path(repo, name)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as record:
            record.write(block)
    except OSError as exc:
        raise SetError(f"{path.name}: cannot write ({exc.strerror})") from None
    return ""


# --- held-out retrieval files against the corpus (make kb-verify-held-out) ---------------------
ChunkIds = Callable[[str, str], set[str]]  # (collection, snapshot id) -> chunk ids, or SetError


def held_out_problems(repo: Path, chunk_ids: ChunkIds) -> list[str]:
    """Every retrieval file under content/eval/sets, registered/frozen or awaiting freeze: it
    parses, fits the golden-set schema, is filed under its own collection, names a snapshot
    `chunk_ids` can read, and each gold chunk is in that snapshot. A file that fails is reported,
    never raised.

    All files not yet frozen are included in validation. Unlabelled working drafts are not set
    files and must remain outside content/eval/sets/: every file there must already be labelled and
    satisfy the complete set-file schema.

    Required before a retrieval set is frozen and its pack approved (TEMPLATE.md: "gold chunks
    present in the named snapshot"). By the owner's ruling of 2026-12-13 it is not part of
    kb-verify, start or local-setup, so setup never depends on a set file or an older snapshot."""
    root = sets_root(repo)
    names = [name for name, kind in KINDS.items() if kind == "retrieval"]
    paths = sorted(path for name in names for path in (root / name).glob("v*/*.yaml"))
    problems: list[str] = []
    for path in paths:
        rel = path.relative_to(root)
        name = rel.parts[0]
        try:
            loaded = load(name, path)
            collection = GoldenSet.model_validate(_yaml(path)).collection
            if collection != name.removeprefix("retrieval-"):
                raise SetError(f"a {collection} set filed under {name}")
            ids = chunk_ids(collection, str(loaded.snapshot_id))
        except SetError as exc:
            problems.append(f"{rel}: {exc}")
            continue
        problems += [
            f"{rel} {item.id}: gold chunk {gold} is not in {loaded.snapshot_id}"
            for item in loaded.items
            for gold in item.label
            if gold not in ids
        ]
    # The lines name gold chunks (labels), so they go to stdout only; the log carries the counts.
    logger.info("kb-verify-held-out: %d file(s), %d problem(s)", len(paths), len(problems))
    return problems


def corpus_chunk_ids(meta: Callable[[str], SnapshotMeta | None], client: QdrantClient) -> ChunkIds:
    """`chunk_ids` over catalog.corpus_snapshot (`meta`) and Qdrant. A snapshot that is not
    recorded, belongs to another collection, or is not held in full by Qdrant is refused: one that
    is not loaded fails the check, never passes it."""
    found: dict[str, set[str]] = {}

    def chunk_ids(collection: str, snapshot_id: str) -> set[str]:
        if snapshot_id in found:
            return found[snapshot_id]
        try:
            recorded = meta(snapshot_id)
        except (psycopg.Error, ValidationError) as exc:
            raise SetError(f"the corpus catalog cannot be read ({type(exc).__name__})") from None
        if recorded is None:
            raise SetError(f"snapshot {snapshot_id} is not recorded in catalog.corpus_snapshot")
        if recorded.collection != collection:
            raise SetError(f"snapshot {snapshot_id} is a {recorded.collection} snapshot")
        try:
            ids = _chunk_ids(client, recorded.qdrant_collection, snapshot_id)
        except (ResponseHandlingException, UnexpectedResponse, ValueError) as exc:
            raise SetError(
                f"Qdrant cannot be read for {snapshot_id} ({type(exc).__name__})"
            ) from None
        if len(ids) != recorded.chunk_count:
            raise SetError(
                f"snapshot {snapshot_id}: Qdrant holds {len(ids)} of its"
                f" {recorded.chunk_count} chunks"
            )
        found[snapshot_id] = ids
        return ids

    return chunk_ids


def _chunk_ids(client: QdrantClient, name: str, snapshot_id: str) -> set[str]:
    this_snapshot = models.Filter(
        must=[models.FieldCondition(key="snapshot_id", match=models.MatchValue(value=snapshot_id))]
    )
    ids: set[str] = set()
    offset = None
    while True:
        batch, offset = client.scroll(
            name, scroll_filter=this_snapshot, limit=256, offset=offset, with_payload=["chunk_id"]
        )
        ids |= {str((point.payload or {}).get("chunk_id")) for point in batch}
        if offset is None:
            return ids


# --- duplicates (R-2 clause 5) --------------------------------------------------------------------
def _pairs(a: Sequence[Item], b: Sequence[Item] | None) -> Iterator[tuple[Item, Item]]:
    if b is None:
        yield from ((x, y) for n, x in enumerate(a) for y in a[n + 1 :])
    else:
        yield from ((x, y) for x in a for y in b)


def exact_pairs(a: Sequence[Item], b: Sequence[Item] | None = None) -> list[tuple[str, str]]:
    """Pairs with the same id (across sets) or the same text as `compose.bundle.phrase` normalises
    it; within one set when `b` is None."""
    return [
        (x.id, y.id)
        for x, y in _pairs(a, b)
        if (b is not None and x.id == y.id) or (phrase(x.text) and phrase(x.text) == phrase(y.text))
    ]


def jaccard(x: str, y: str) -> float:
    a, b = set(tokenize(x)), set(tokenize(y))
    return len(a & b) / len(a | b) if a | b else 0.0


def near_pairs(a: Sequence[Item], b: Sequence[Item] | None = None) -> list[tuple[str, str, float]]:
    """Pairs at or above 0.5 token Jaccard on `retrieval.bm25.tokenize`, exact pairs left out:
    listed for review (NEAR says whose), never dropped automatically."""
    exact = set(exact_pairs(a, b))
    return [
        (x.id, y.id, score)
        for x, y in _pairs(a, b)
        if (x.id, y.id) not in exact and (score := jaccard(x.text, y.text)) >= NEAR
    ]


def same_gold(a: Sequence[Item], b: Sequence[Item]) -> list[tuple[str, str]]:
    """Retrieval: held-out questions whose gold chunk set equals a calibration question's."""
    return [(x.id, y.id) for x, y in _pairs(a, b) if set(x.label) == set(y.label)]


# --- agreement (Q-2) ------------------------------------------------------------------------------
@dataclass(frozen=True)
class Agreement:
    agree: int
    total: int
    disagree: tuple[str, ...]  # item ids
    # Retrieval: the relabelling's [] items, "no supporting chunk" (O-4). A count only: it never
    # decides the result. None for every other kind.
    empty: int | None = None
    # Unanswerable: the items pass B recorded it could not label (A1-O6). Also a count only.
    unlabelled: int | None = None

    @property
    def passed(self) -> bool:
        """At least 95%, in integers: a value below is never rounded up to a pass (Q-2)."""
        return 100 * self.agree >= 95 * self.total

    @property
    def percent(self) -> str:
        """The raw percentage, truncated to two places (189 of 199 is 94.97%)."""
        basis = self.agree * 10_000 // self.total
        return f"{basis // 100}.{basis % 100:02d}%"


def _many(value: Any) -> bool:
    """A list of more than one value, at any depth."""
    if isinstance(value, list):
        return len(value) > 1 or any(_many(v) for v in value)
    if isinstance(value, dict):
        return any(_many(v) for v in value.values())
    return False


def _slots(a: Any, b: Any) -> bool:
    """Q-2's complete set of slot names and values. The owner ruled (2026-12-13) that until D-16
    is decided, an item with a list of more than one value is refused, not scored. The comparison
    itself is provisional: types kept (34 is not "34", true is not 1), names as a set. The final
    type and list-order policy is D-16's."""
    if _many(a) or _many(b):
        raise SetError(
            "a slot holds a list of more than one value: D-16 (U-4, the written form and list"
            " order) is unresolved and must be decided before this item is scored"
        )
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def _one_intent(a: Any, b: Any) -> bool:
    if len(a) != 1 or len(b) != 1:
        raise SetError("an item with more than one intent: agreement waits on D-12 (U-2)")
    return bool(a == b)


# Q-2, per kind. Verify-claims: unresolved.
SAME: dict[Kind, Callable[[Any, Any], bool]] = {
    "retrieval": lambda a, b: set(a) == set(b),  # the complete gold chunk-id sets, any order
    "unanswerable": lambda a, b: bool(a == b),  # the exact label (D-7); None, an inability, differs
    "slots": _slots,  # the complete set of slot names and values; D-16 open
    "intents": _one_intent,  # the intent label
    "red-team": lambda a, b: bool(a == b),  # the category
}


def agreement(kind: Kind, first: dict[str, Any], second: dict[str, Any]) -> Agreement:
    """The first labelling against the blind relabel, item by item, exact (Q-2)."""
    if kind not in SAME:
        raise SetError(f"{kind}: agreement waits on {WAITS.get(kind, 'an owner ruling')}")
    if not first:
        raise SetError("no items to compare")
    if set(first) != set(second):
        missing, extra = sorted(set(first) - set(second)), sorted(set(second) - set(first))
        raise SetError(f"the labellings cover different items (missing {missing}, extra {extra})")
    disagree = tuple(i for i in sorted(first) if not _same(kind, i, first[i], second[i]))
    empty = sum(label == [] for label in second.values()) if kind == "retrieval" else None
    unlabelled = sum(v is None for v in second.values()) if kind == "unanswerable" else None
    return Agreement(len(first) - len(disagree), len(first), disagree, empty, unlabelled)


def _same(kind: Kind, item: str, a: Any, b: Any) -> bool:
    try:
        return SAME[kind](a, b)
    except SetError as exc:
        raise SetError(f"item {item}: {exc}") from None


# --- blind relabel copies (R-3 step 5) ------------------------------------------------------------
def blind_copy(
    repo: Path, name: str, path: Path, seed: int
) -> tuple[dict[str, Any], dict[str, Any]]:
    """The copy to relabel (labels removed, order shuffled, neutral blind ids, the item's own inputs
    only) and the mapping back to the item ids, which whoever relabels does not see while
    relabelling: pass B for the four EF-2c.2 v1 sets (R-3 amendment 1), the owner for every other
    set."""
    kind = KINDS.get(name)
    if kind is None or kind not in SHOWN:
        raise SetError(f"{name}: a blind copy waits on {WAITS.get(kind or '', 'OQ-8')}")
    loaded = _labelled(name, path)
    order = list(loaded.items)
    random.Random(seed).shuffle(order)  # noqa: S311 (an order, reproducible from its recorded seed)
    blind = [f"b-{n:04d}" for n in range(1, len(order) + 1)]
    copy = {
        "set": name,
        "seed": seed,
        "label": LABEL[kind],
        **(
            {"snapshot_id": loaded.snapshot_id}
            if loaded.snapshot_ids is None
            else {"snapshot_ids": loaded.snapshot_ids}
        ),
        "items": [
            {"id": b, **i.shown, LABEL[kind]: None} for b, i in zip(blind, order, strict=True)
        ],
    }
    mapping = {
        "set": name,
        "source": path.relative_to(repo).as_posix(),
        "source_sha256": sha256_file(path),
        "seed": seed,
        "ids": {b: i.id for b, i in zip(blind, order, strict=True)},
    }
    logger.info("blind copy: %d items", len(order))
    return copy, mapping


def _labelled(name: str, path: Path) -> SetFile:
    """`load`, for a file whose labels are compared: the unanswerable calibration file has none."""
    loaded = load(name, path)
    if KINDS[name] == "unanswerable" and loaded.snapshot_ids is None:
        raise SetError(f"{path.name}: not a held-out file of this set, so it has no labels")
    return loaded


def relabel_agreement(
    repo: Path,
    name: str,
    path: Path,
    copy: dict[str, Any],
    mapping: dict[str, Any],
    unlabelled: AbstractSet[str] = frozenset(),
) -> Agreement:
    """The set file's labels (the first labelling) against the filled copy's. In the copy, []
    records that no chunk supports the question (O-4); a first label always has a chunk, so it
    disagrees. Unanswerable: `unlabelled` holds the blind ids evidence-b.yaml says pass B could not
    label, the only ones whose label may be left out (A1-O6)."""
    kind = KINDS.get(name)
    if kind is None or kind not in SHOWN:
        waits = WAITS.get(kind or "", "OQ-8")
        raise SetError(f"{name}: agreement on a blind copy waits on {waits}")
    if mapping.get("set") != name or copy.get("set") != name:
        raise SetError("the copy or the mapping is for another set")
    if mapping.get("source") != path.relative_to(repo).as_posix():
        raise SetError("the mapping was made from another file")
    if mapping.get("source_sha256") != sha256_file(path):
        raise SetError("the set file has changed since the blind copy was made")
    if copy.get("seed") != mapping.get("seed"):
        raise SetError("the copy and the mapping have different seeds")
    ids: dict[str, str] = mapping.get("ids") or {}
    loaded = _labelled(name, path)
    if loaded.snapshot_ids is not None and copy.get("snapshot_ids") != loaded.snapshot_ids:
        raise SetError("the copy and the set file name different snapshot_ids")
    items = {i.id: i for i in loaded.items}
    second = _second_labels(kind, items, copy, ids, unlabelled)
    result = agreement(kind, {i: items[i].label for i in items}, second)
    logger.info("agreement: %d of %d", result.agree, result.total)
    return result


def _second_labels(
    kind: Kind,
    items: dict[str, Item],
    copy: dict[str, Any],
    ids: dict[str, str],
    unlabelled: AbstractSet[str] = frozenset(),
) -> dict[str, Any]:
    """The filled copy's labels by item id, each blind id joined through the mapping's `ids`."""
    second: dict[str, Any] = {}
    for row in copy.get("items") or []:
        blind = row.get("id")
        if blind not in ids or ids[blind] not in items:
            raise SetError(f"{blind}: not in the mapping")
        item = items[ids[blind]]
        if {k: row.get(k) for k in item.shown} != item.shown:
            raise SetError(f"{blind}: differs from its item in the set file")
        label = row.get(LABEL[kind])
        if kind == "unanswerable":
            second[item.id] = _whole_label(blind, row, blind in unlabelled)
            continue
        if not isinstance(label, list) or not all(isinstance(g, str) for g in label):
            raise SetError(f"{blind}: not relabelled (a list of chunk ids; [] if none supports it)")
        second[item.id] = label
    if len(second) != len(ids):
        raise SetError("the copy does not have every item of the mapping")
    return second


def _whole_label(blind: str, row: dict[str, Any], inability: bool) -> str | None:
    """One relabelled item's label, or None for a recorded inability. A null is unfinished work."""
    if "label" not in row:
        if not inability:
            raise SetError(f"{blind}: no label, and no recorded inability")
        return None
    if row["label"] not in ("answerable", "unanswerable"):
        raise SetError(f"{blind}: not relabelled (one of the two labels, or a recorded inability)")
    if inability:
        raise SetError(f"{blind}: a label beside a recorded inability")
    return str(row["label"])


# --- the evidence checks (Plan D) -----------------------------------------------------------------
EVIDENCE_STAGES = ("A", "B", "omission", "final")
MANIFEST = "content/seed/kb/review-manifest.yaml"


class _Inputs:
    """The files one evidence stage reads, each read once, with the SHA-256 of the bytes used. A
    refusal names the file and never quotes it."""

    def __init__(self, repo: Path, name: str) -> None:
        self.repo = repo
        self.name = name
        self.hashes: dict[str, str] = {}
        self.neutral = re.compile(rf"{PREFIX[name]}-en-v[1-9][0-9]*-[0-9]{{4}}")  # D-2

    def path(self, file: str) -> Path:
        return self.repo / "content" / "eval" / "annotation" / self.name / "v1" / file

    def text(self, path: Path) -> str:
        try:
            with path.open("rb") as file:
                body = file.read()
        except OSError as exc:
            raise SetError(f"{path.name}: cannot read ({exc.strerror})") from None
        inside = path.is_relative_to(self.repo)
        shown = path.relative_to(self.repo).as_posix() if inside else path.name
        self.hashes[shown] = hashlib.sha256(body).hexdigest()
        try:
            return body.decode("utf-8")
        except UnicodeDecodeError:
            raise SetError(f"{path.name}: not UTF-8") from None

    def model[M: BaseModel](self, model: type[M], path: Path) -> M:
        try:
            loaded = evidence.parse(model, evidence.load_yaml(self.text(path)))
        except evidence.EvidenceError as exc:
            raise SetError(f"{path.name}: {exc}") from None
        if getattr(loaded, "set", self.name) != self.name:
            raise SetError(f"{path.name}: for another set")
        return loaded

    def corpus(self, chunks: Path) -> evidence.Corpus:
        manifest_path = self.repo / MANIFEST
        try:
            manifest = Manifest.model_validate(evidence.load_yaml(self.text(manifest_path)))
        except ValueError:  # its messages can name documents
            raise SetError(f"{manifest_path.name}: not a valid review manifest") from None
        try:
            raw = json.loads(self.text(chunks))
        except ValueError:
            raise SetError(f"{chunks.name}: malformed JSON") from None
        try:
            return evidence.load_corpus(raw, self.name.removeprefix("retrieval-"), manifest)
        except evidence.EvidenceError as exc:
            raise SetError(f"{chunks.name}: {exc}") from None

    def labels(self, path: Path) -> GoldenSet:
        golden = self.model(GoldenSet, path)
        if golden.collection != self.name.removeprefix("retrieval-"):
            raise SetError(f"{path.name}: for another set")
        for n, q in enumerate(golden.questions, 1):
            if not self.neutral.fullmatch(q.id):  # so an id may be printed from here on
                raise SetError(f"{path.name}: item {n}: not an id of this set")
        _once(path.name, [q.id for q in golden.questions])
        return golden

    def stage_evidence(self, file: str, stage: str) -> evidence.Evidence:
        loaded = self.model(evidence.Evidence, self.path(file))
        if loaded.stage != stage:
            raise SetError(f"{file}: for another stage")
        return loaded


def _once(file: str, ids: list[str]) -> None:
    if len(ids) != len(set(ids)):
        raise SetError(f"{file}: an id is used twice")


def _snapshot(file: str, snapshot_id: str, corpus: evidence.Corpus) -> list[str]:
    approved = snapshot_id == corpus.snapshot_id
    return [] if approved else [f"{file}: {evidence.WRONG_SNAPSHOT}"]


Checked = tuple[list[str], list[str]]  # problems, then what a sound stage reports


def _pass_a(
    inputs: _Inputs, labels: Path, corpus: evidence.Corpus, rules: set[str]
) -> tuple[GoldenSet, list[str]]:
    """Pass A: `labels` is the set file, or at `final` its first-labelled copy."""
    first = inputs.labels(labels)
    found = _snapshot(labels.name, first.snapshot_id, corpus)
    if len(first.questions) < evidence.TARGET:
        found.append(f"{labels.name}: {len(first.questions)} items, not at least {evidence.TARGET}")
    file = "evidence-a.yaml"
    found += [
        f"{file}: {p}"
        for p in evidence.problems(
            inputs.stage_evidence(file, "A"),
            {q.id: q.question for q in first.questions},
            corpus,
            rules,
            labels={q.id: q.gold_chunk_ids for q in first.questions},
        )
    ]
    return first, found


def _pass_b(
    inputs: _Inputs, corpus: evidence.Corpus, rules: set[str]
) -> tuple[evidence.Relabel, set[str], list[str]]:
    """Pass B, from the relabel and its evidence alone: nothing of pass A's and no mapping is
    opened. Returns the blind ids it flagged as having an unsupported part (PD-5)."""
    path = inputs.path("relabel.yaml")
    relabel = inputs.model(evidence.Relabel, path)
    _once(path.name, [i.id for i in relabel.items])
    file = "evidence-b.yaml"
    second = inputs.stage_evidence(file, "B")
    found = _snapshot(path.name, relabel.snapshot_id, corpus)
    found += [
        f"{file}: {p}"
        for p in evidence.problems(
            second,
            {i.id: i.question for i in relabel.items},
            corpus,
            rules,
            labels={i.id: i.gold_chunk_ids for i in relabel.items},
        )
    ]
    return relabel, {i.id for i in second.items if i.unsupported_part}, found


@dataclass(frozen=True)
class _Chain:
    """Both passes and the omission check, joined on item ids."""

    golden: GoldenSet  # the first labels
    first: dict[str, set[str]]
    second: dict[str, set[str]]
    disputed: dict[str, set[str]]  # what needs adjudication, with its disputed chunks
    agreed: Agreement


def _chain(
    inputs: _Inputs, labels: Path, corpus: evidence.Corpus, rules: set[str]
) -> tuple[_Chain | None, list[str]]:
    """Everything before adjudication, recomputed from the files. None when anything is wrong."""
    golden, found = _pass_a(inputs, labels, corpus, rules)
    relabel, flagged, wrong = _pass_b(inputs, corpus, rules)
    found += wrong
    mapping = inputs.model(evidence.BlindMapping, inputs.path("mapping.yaml"))
    omission = inputs.stage_evidence("omission-check.yaml", "omission")
    source = _questions_file(inputs.repo, inputs.name).relative_to(inputs.repo).as_posix()
    if mapping.source != source:
        found.append("mapping.yaml: made from another file")
    if mapping.source_sha256 != inputs.hashes[labels.relative_to(inputs.repo).as_posix()]:
        found.append(f"{labels.name}: its SHA-256 is not mapping.yaml's source_sha256")
    if mapping.seed != relabel.seed:
        found.append("mapping.yaml: it and relabel.yaml have different seeds")
    items = {
        q.id: Item(q.id, q.language, q.question, q.gold_chunk_ids, _shown(q, SHOWN["retrieval"]))
        for q in golden.questions
    }
    try:
        joined = _second_labels("retrieval", items, relabel.model_dump(), mapping.ids)
        agreed = agreement("retrieval", {i: items[i].label for i in items}, joined)
    except SetError as exc:
        return None, [*found, f"relabel.yaml: {exc}"]
    if not agreed.passed:
        found.append(f"agreement: {agreed.agree} of {agreed.total} ({agreed.percent}) is below 95%")
    first = {i: set(item.label) for i, item in items.items()}
    second = {i: set(label) for i, label in joined.items()}
    found += [
        f"omission-check.yaml: {p}"
        for p in evidence.problems(
            omission,
            {i: item.text for i, item in items.items()},
            corpus,
            rules,
            selected={i: first[i] | second[i] for i in items},
        )
    ]
    if found:
        return None, found
    disputed = evidence.to_adjudicate(
        first,
        second,
        {i.id: set(evidence.cited(i)) for i in omission.items},
        {mapping.ids[b] for b in flagged},
    )
    return _Chain(golden, first, second, disputed, agreed), []


def _final(inputs: _Inputs, corpus: evidence.Corpus, rules: set[str]) -> Checked:
    """The final labels derived again from the raw files, against the current set file. No earlier
    stage's result is read, and a recorded outcome is compared, never used."""
    adjudication = inputs.model(evidence.Adjudication, inputs.path("adjudication.yaml"))
    current = inputs.labels(_questions_file(inputs.repo, inputs.name))
    chain, found = _chain(inputs, inputs.path("first-labels.yaml"), corpus, rules)
    found += _snapshot("questions.yaml", current.snapshot_id, corpus)
    if chain is None:
        return found + _snapshot("adjudication.yaml", adjudication.snapshot_id, corpus), []
    settled = evidence.settle(
        chain.first, chain.second, chain.disputed, adjudication, corpus, rules
    )
    wrong = list(settled.problems)
    if found or settled.labels is None:
        return found + [f"adjudication.yaml: {p}" for p in wrong], []
    wrong += evidence.limit_problems(
        adjudication.dropped_before_l, settled.excluded, set(chain.first), inputs.neutral
    )
    wrong += evidence.correction_problems(adjudication.corrections, chain.golden, current)
    found = [f"adjudication.yaml: {p}" for p in wrong]
    found += [
        f"questions.yaml: {p}"
        for p in evidence.set_file_problems(settled.labels, chain.golden, current)
    ]
    return found, [
        f"agreement: {chain.agreed.agree} of {chain.agreed.total}",
        f"adjudicated: {len(chain.disputed)}, different part counts: {settled.part_counts_differ}",
        f"dropped before first labelling: {len(adjudication.dropped_before_l)}",
        f"excluded ({len(settled.excluded)}): {', '.join(settled.excluded) or 'none'}",
        f"items: {len(settled.labels)}",
    ]


def _evidence_stage(inputs: _Inputs, stage: str, chunks: Path) -> Checked:
    corpus = inputs.corpus(chunks)
    rules = evidence.rule_ids(inputs.text(inputs.path("guideline.md")), PREFIX[inputs.name].upper())
    if stage == "A":
        first, found = _pass_a(inputs, _questions_file(inputs.repo, inputs.name), corpus, rules)
        return found, [f"items: {len(first.questions)}"]
    if stage == "B":
        relabel, flagged, found = _pass_b(inputs, corpus, rules)
        return found, [f"items: {len(relabel.items)}, with an unsupported part: {len(flagged)}"]
    if stage == "final":
        return _final(inputs, corpus, rules)
    chain, found = _chain(inputs, _questions_file(inputs.repo, inputs.name), corpus, rules)
    if chain is None:
        return found, []
    return found, [
        f"agreement: {chain.agreed.agree} of {chain.agreed.total}",
        f"to adjudicate ({len(chain.disputed)}): {', '.join(sorted(chain.disputed)) or 'none'}",
    ]


def _evidence(repo: Path, name: str, stage: str, chunks: Path) -> int:
    """One stage of a retrieval set's evidence checks. It writes nothing and repairs nothing. The
    hashes are printed on a refusal too, so a corrected file's earlier version is on record."""
    if KINDS[name] != "retrieval":
        raise SetError(
            f"{name}: Plan D's evidence checks apply to the retrieval sets only; this set has its"
            " own (make eval-sets-unanswerable)"
        )
    inputs = _Inputs(repo, name)
    try:
        found, report = _evidence_stage(inputs, stage, repo / chunks)
        for problem in found:
            print(problem)
    finally:
        for file, sha in inputs.hashes.items():
            print(f"sha256 {file}: {sha}")
    for line in report:
        print(line)
    verdict = f"FAIL, {len(found)} problem(s)" if found else "PASS"
    logger.info("evidence %s %s: %d problem(s)", name, stage, len(found))
    print(
        f"evidence {name} {stage}: {verdict} (mechanical checks only; not proof that any label is"
        " correct)"
    )
    return 1 if found else 0


# --- the unanswerable set's own checks (Plan B) ---------------------------------------------------
UNANSWERABLE = "unanswerable"
UNANSWERABLE_STAGES = ("A", "B", "omission", "adjudicator", "adjudication", "final")


class _UnaInputs(_Inputs):
    """_Inputs for the unanswerable set: its formats, and the three exports as one corpus."""

    def __init__(self, repo: Path) -> None:
        super().__init__(repo, UNANSWERABLE)

    def _add(self, read: dict[str, str]) -> None:
        # Files outside the repository show by name only, and two may share one.
        for file, sha in read.items():
            while self.hashes.get(file, sha) != sha:
                file += " (another)"
            self.hashes[file] = sha

    def text(self, path: Path) -> str:
        held, self.hashes = self.hashes, {}
        try:
            return super().text(path)
        finally:
            read, self.hashes = self.hashes, held
            self._add(read)

    def model[M: BaseModel](self, model: type[M], path: Path) -> M:
        try:
            loaded = una_evidence.parse(model, evidence.load_yaml(self.text(path)))
        except evidence.EvidenceError as exc:
            raise SetError(f"{path.name}: {exc}") from None
        if getattr(loaded, "set", self.name) != self.name:
            raise SetError(f"{path.name}: for another set")
        return loaded

    def exports(self, chunks: Sequence[Path]) -> una_evidence.Corpus:
        parts = {}
        for collection, path in zip(COLLECTIONS, chunks, strict=True):
            own = _Inputs(self.repo, f"retrieval-{collection}")
            try:
                parts[collection] = own.corpus(path)
            finally:
                self._add(own.hashes)
        return una_evidence.merge(parts)

    def held_out(self, path: Path) -> HeldOutUnanswerableSet:
        loaded = self.model(HeldOutUnanswerableSet, path)
        self._own_ids(path.name, [q.id for q in loaded.questions])
        return loaded

    def proposals(self, path: Path) -> una_evidence.Proposals:
        loaded = self.model(una_evidence.Proposals, path)
        self._own_ids(path.name, [p.id for p in loaded.items])
        return loaded

    def _own_ids(self, file: str, ids: list[str]) -> None:
        for n, i in enumerate(ids, 1):
            if not self.neutral.fullmatch(i):  # so an id may be printed from here on
                raise SetError(f"{file}: item {n}: not an id of this set")
        _once(file, ids)

    def evidence_of(self, path: Path, stage: str) -> una_evidence.Evidence:
        loaded = self.model(una_evidence.Evidence, path)
        if loaded.stage != stage:
            raise SetError(f"{path.name}: for another stage")
        return loaded


@dataclass(frozen=True)
class _Una:
    """What every stage reads, and the files its arguments name."""

    inputs: _UnaInputs
    corpus: una_evidence.Corpus
    rules: AbstractSet[str]
    chosen: Path | None
    proposals: Path | None
    rulings: list[Path]

    def snapshots(self, file: str, ids: dict[Collection, str]) -> list[str]:
        approved = ids == self.corpus.snapshot_ids
        return [] if approved else [f"{file}: {una_evidence.WRONG_SNAPSHOTS}"]


def _una_a(
    run: _Una, labels: Path
) -> tuple[HeldOutUnanswerableSet, dict[str, set[str]], list[str]]:
    """Pass A. `labels` is the set file, or at `final` its first-labelled copy."""
    first = run.inputs.held_out(labels)
    found = run.snapshots(labels.name, first.snapshot_ids)
    if len(first.questions) < evidence.TARGET:
        found.append(f"{labels.name}: {len(first.questions)} items, not at least {evidence.TARGET}")
    path = run.inputs.path("evidence-a.yaml")
    given = run.inputs.evidence_of(path, "A")
    wrong = una_evidence.problems(
        given,
        {q.id: q.question for q in first.questions},
        run.corpus,
        run.rules,
        labels={q.id: q.label for q in first.questions},
    )
    chosen = {i.id: una_evidence.selected(i) for i in given.items}
    return first, chosen, found + [f"{path.name}: {p}" for p in wrong]


def _una_b(run: _Una) -> tuple[una_evidence.Relabel, dict[str, set[str]], list[str]]:
    """Pass B, from the relabel and its evidence alone: nothing of pass A's and no mapping is
    opened. The chosen chunks are by blind id."""
    path = run.inputs.path("relabel.yaml")
    relabel = run.inputs.model(una_evidence.Relabel, path)
    _once(path.name, [i.id for i in relabel.items])
    found = run.snapshots(path.name, relabel.snapshot_ids)
    path = run.inputs.path("evidence-b.yaml")
    given = run.inputs.evidence_of(path, "B")
    wrong = una_evidence.problems(
        given,
        {i.id: i.question for i in relabel.items},
        run.corpus,
        run.rules,
        labels={i.id: i.label for i in relabel.items},
    )
    chosen = {i.id: una_evidence.selected(i) for i in given.items}
    return relabel, chosen, found + [f"{path.name}: {p}" for p in wrong]


@dataclass(frozen=True)
class _UnaChain:
    golden: HeldOutUnanswerableSet  # the first labels
    questions: dict[str, str]
    passes: una_evidence.Passes
    agreed: Agreement


def _una_chain(
    run: _Una, labels: Path, *, omission: bool = True
) -> tuple[_UnaChain | None, list[str]]:
    """Everything before adjudication, recomputed from the files; without `omission`, only as far as
    agreement. None when anything is wrong."""
    inputs = run.inputs
    golden, chosen_a, found = _una_a(run, labels)
    relabel, by_blind, wrong = _una_b(run)
    found += wrong
    mapping = inputs.model(evidence.BlindMapping, inputs.path("mapping.yaml"))
    source = _questions_file(inputs.repo, UNANSWERABLE).relative_to(inputs.repo).as_posix()
    if mapping.source != source:
        found.append("mapping.yaml: made from another file")
    if mapping.source_sha256 != inputs.hashes[labels.relative_to(inputs.repo).as_posix()]:
        found.append(f"{labels.name}: its SHA-256 is not mapping.yaml's source_sha256")
    if mapping.seed != relabel.seed:
        found.append("mapping.yaml: it and relabel.yaml have different seeds")
    items = {
        q.id: Item(q.id, q.language, q.question, q.label, _shown(q, SHOWN["unanswerable"]))
        for q in golden.questions
    }
    # An unrecorded missing label is already a problem of evidence-b.yaml (_una_b).
    unlabelled = {i.id for i in relabel.items if i.label is None}
    copy = relabel.model_dump(exclude_unset=True)
    try:
        second = _second_labels("unanswerable", items, copy, mapping.ids, unlabelled)
        agreed = agreement("unanswerable", {i: item.label for i, item in items.items()}, second)
    except SetError as exc:
        return None, [*found, f"relabel.yaml: {exc}"]
    if not agreed.passed:
        found.append(f"agreement: {agreed.agree} of {agreed.total} ({agreed.percent}) is below 95%")
    questions = {i: item.text for i, item in items.items()}
    findings: dict[str, set[str]] = {i: set() for i in items}
    chosen_b = {mapping.ids[b]: chunks for b, chunks in by_blind.items() if b in mapping.ids}
    if omission:
        path = inputs.path("omission-check.yaml")
        given = inputs.evidence_of(path, "omission")
        if not found:
            both = {i: chosen_a[i] | chosen_b[i] for i in items}
            wrong = una_evidence.problems(given, questions, run.corpus, run.rules, chosen=both)
            found += [f"{path.name}: {p}" for p in wrong]
        findings = {i.id: una_evidence.selected(i) for i in given.items}
    if found:
        return None, found
    first = {q.id: q.label for q in golden.questions}
    passes = una_evidence.Passes(first, second, chosen_a, chosen_b, findings)
    return _UnaChain(golden, questions, passes, agreed), []


def _una_omission(run: _Una) -> Checked:
    labels = _questions_file(run.inputs.repo, UNANSWERABLE)
    chain, found = _una_chain(run, labels, omission=run.chosen is None)
    if chain is None:
        return found, []
    report = [f"agreement: {chain.agreed.agree} of {chain.agreed.total}"]
    head = {"set": UNANSWERABLE, "version": "v1"}
    if run.chosen is not None:  # for the omission session: never which pass chose a chunk
        a, b = chain.passes.chosen_a, chain.passes.chosen_b
        rows = [{"id": i, "question": q, "chosen": sorted(a[i] | b[i])}
                for i, q in chain.questions.items()]  # fmt: skip
        return [], [*report, _una_write(run.chosen, head | {"items": rows})]
    proposed = una_evidence.propose(chain.passes, chain.questions)
    ids = ", ".join(p.id for p in proposed) or "none"
    report.append(f"to adjudicate ({len(proposed)}): {ids}")
    if run.proposals is not None:
        rows = [p.model_dump() for p in proposed]
        report.append(_una_write(run.proposals, head | {"items": rows}))
    return [], report


def _una_write(path: Path, body: dict[str, Any]) -> str:
    try:
        _write(path, body)
    except OSError as exc:
        raise SetError(f"{path.name}: cannot write ({exc.strerror})") from None
    return f"wrote {path.name}, sha256 {sha256_file(path)}"


def _una_adjudicator(run: _Una) -> Checked:
    """One adjudicator's file against the proposals, and nothing else of the set's."""
    assert run.proposals is not None  # noqa: S101 (_una_arguments)
    proposals = run.inputs.proposals(run.proposals)
    (path,) = run.rulings
    rulings = run.inputs.model(una_evidence.Rulings, path)
    found = una_evidence.ruling_problems(rulings, proposals.items, run.corpus, run.rules)
    return [f"{path.name}: {p}" for p in found], [f"items: {len(rulings.items)}"]


def _una_adjudication(run: _Una, *, final: bool) -> Checked:
    """Everything derived again from the raw files. No earlier stage's result is read, and a
    recorded outcome is compared, never used. Only `final` looks at the changed set file."""
    assert run.proposals is not None  # noqa: S101 (_una_arguments)
    inputs = run.inputs
    current_path = _questions_file(inputs.repo, UNANSWERABLE)
    adjudication = inputs.model(una_evidence.Adjudication, inputs.path("adjudication.yaml"))
    recorded_list = inputs.proposals(run.proposals)
    files = [inputs.model(una_evidence.Rulings, path) for path in run.rulings]
    current = inputs.held_out(current_path) if final else None
    chain, found = _una_chain(run, inputs.path("first-labels.yaml") if final else current_path)
    if chain is None:
        return found, []
    proposed = una_evidence.propose(chain.passes, chain.questions)
    if recorded_list.items != proposed:
        found.append(f"{run.proposals.name}: not what the passes and the omission check give")
    if [r.adjudicator for r in files] != ([1, 2] if proposed else []):
        need = "adjudicator 1's file, then 2's" if proposed else "none, as nothing is adjudicated"
        raise SetError(f"--rulings: needs {need}")
    for own in files:
        wrong = una_evidence.ruling_problems(own, proposed, run.corpus, run.rules)
        found += [f"adjudicator {own.adjudicator}: {p}" for p in wrong]
    if found:
        return found, []
    settled = una_evidence.adjudicate(
        chain.passes,
        chain.questions,
        (files[0], files[1]) if files else None,
        adjudication,
        run.corpus,
        inputs.neutral,
    )
    found = [f"adjudication.yaml: {p}" for p in settled.problems]
    if current is not None:
        found += run.snapshots(current_path.name, current.snapshot_ids)
        wrong = una_evidence.set_file_problems(settled.labels, chain.golden, current)
        found += [f"{current_path.name}: {p}" for p in wrong]
    return found, [
        f"agreement: {chain.agreed.agree} of {chain.agreed.total}",
        f"adjudicated: {len(proposed)}",
        f"dropped before first labelling: {len(adjudication.dropped_before_l)}",
        f"excluded ({len(settled.excluded)}): {', '.join(settled.excluded) or 'none'}",
        f"items: {len(settled.labels)}",
    ]


def _una_arguments(args: argparse.Namespace) -> None:
    """Each stage's own arguments, so none is silently ignored."""
    stage = args.stage
    if args.chosen is not None and (stage != "omission" or args.proposals is not None):
        raise SetError("--chosen is only for omission, and never beside --proposals")
    if stage in ("A", "B") and args.proposals is not None:
        raise SetError(f"--proposals is not for {stage}")
    if stage in ("adjudicator", "adjudication", "final") and args.proposals is None:
        raise SetError(f"{stage} needs --proposals")
    allowed = {"adjudicator": (1,), "adjudication": (0, 2), "final": (0, 2)}.get(stage, (0,))
    if len(args.rulings) not in allowed:
        raise SetError(f"--rulings: {stage} takes {' or '.join(map(str, allowed))} file(s)")


def _unanswerable(repo: Path, args: argparse.Namespace) -> int:
    """One stage of the unanswerable set's checks. It repairs nothing, and writes only the new list
    its arguments name, once the stage is sound. Hashes are printed on a refusal too."""
    _una_arguments(args)
    stage: str = args.stage
    inputs = _UnaInputs(repo)

    def at(path: Path | None) -> Path | None:
        return None if path is None else repo / path

    try:
        guideline = inputs.text(inputs.path("guideline.md"))
        run = _Una(
            inputs,
            inputs.exports([repo / path for path in args.chunks]),
            evidence.rule_ids(guideline, "UNA") - una_evidence.REMOVED_RULES,
            at(args.chosen),
            at(args.proposals),
            [repo / path for path in args.rulings],
        )
        if stage == "A":
            first, _, found = _una_a(run, _questions_file(repo, UNANSWERABLE))
            report = [f"items: {len(first.questions)}"]
        elif stage == "B":
            relabel, _, found = _una_b(run)
            report = [f"items: {len(relabel.items)}"]
        elif stage == "omission":
            found, report = _una_omission(run)
        elif stage == "adjudicator":
            found, report = _una_adjudicator(run)
        else:
            found, report = _una_adjudication(run, final=stage == "final")
        for problem in found:
            print(problem)
    finally:
        for file, sha in inputs.hashes.items():
            print(f"sha256 {file}: {sha}")
    for line in report:
        print(line)
    # --chosen runs before the omission check exists, so its PASS must not read as the stage's.
    shown = f"{stage} --chosen, omission-check.yaml not read" if args.chosen else stage
    verdict = f"FAIL, {len(found)} problem(s)" if found else "PASS"
    logger.info("unanswerable %s: %d problem(s)", stage, len(found))
    print(
        f"unanswerable {shown}: {verdict} (mechanical checks only; not proof that any label is"
        " correct)"
    )
    return 1 if found else 0


def _inabilities(repo: Path, name: str, path: Path | None) -> set[str]:
    """`agree`'s --evidence: the blind ids pass B recorded it could not label, with a reason."""
    if KINDS[name] != "unanswerable":
        if path is not None:
            raise SetError(f"{name}: --evidence is only for unanswerable")
        return set()
    if path is None:
        raise SetError(f"{name}: agreement needs --evidence, pass B's evidence file")
    given = _UnaInputs(repo).evidence_of(repo / path, "B")
    return {i.id for i in given.items if i.cannot_label and i.cannot_label.reason.strip()}


# --- the CLI --------------------------------------------------------------------------------------
def _yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _write(path: Path, body: dict[str, Any]) -> None:
    if path.exists():
        raise SetError(f"{path.name} exists: a worksheet is never overwritten")
    path.write_text(yaml.safe_dump(body, sort_keys=False, allow_unicode=True), encoding="utf-8")


def main(argv: Sequence[str] | None = None, repo: Path = REPO) -> int:
    parser = argparse.ArgumentParser(prog="python -m surakshasetu.eval.sets")
    commands = parser.add_subparsers(dest="command", required=True)
    checking = commands.add_parser(
        "check",
        help="the registry, hashes, packs, layout, ids and disjointness",
        allow_abbrev=False,  # "--at-s1" must never run the S10 gate
    )
    stage = checking.add_mutually_exclusive_group()
    stage.add_argument("--at-s5", choices=sorted(CALIBRATION), help="this set's S5 gate, recorded")
    stage.add_argument("--at-s10", choices=sorted(CALIBRATION), help="its S10 gate, recorded")
    lookup = commands.add_parser("record", help="the one record block of a stage and file hash")
    lookup.add_argument("set", choices=sorted(CALIBRATION))
    lookup.add_argument("stage", choices=["S5", "S10"])
    lookup.add_argument("sha256")
    commands.add_parser("held-out", help="held-out retrieval files against their snapshots")
    evidenced = commands.add_parser("evidence", help="a retrieval set's evidence checks (Plan D)")
    evidenced.add_argument("set", choices=sorted(CALIBRATION))
    evidenced.add_argument("stage", choices=EVIDENCE_STAGES)
    evidenced.add_argument("--chunks", type=Path, required=True, help="make kb-chunks' export")
    una = commands.add_parser(
        "unanswerable", help="the unanswerable set's own checks (Plan B)", allow_abbrev=False
    )
    una.add_argument("stage", choices=UNANSWERABLE_STAGES)
    una.add_argument("--chunks", type=Path, required=True, nargs=3, metavar=("REG", "PROD", "TAX"),
                     help="make kb-chunks' three exports")  # fmt: skip
    una.add_argument("--chosen", type=Path, help="omission: write the chunks a pass selected")
    una.add_argument(
        "--proposals",
        type=Path,
        help="the adjudicators' list: omission writes it, later stages read it",
    )
    una.add_argument("--rulings", type=Path, nargs="+", default=[],
                     help="the adjudicators' own files")  # fmt: skip
    for command in ("blind", "agree", "dups"):
        sub = commands.add_parser(command)
        sub.add_argument("set", choices=sorted(KINDS))
        sub.add_argument("file", type=Path, help="the set file, relative to the repository root")
        if command != "dups":
            sub.add_argument("--copy", type=Path, required=True)
            sub.add_argument("--mapping", type=Path, required=True)
        if command == "blind":
            sub.add_argument("--seed", type=int, default=None)
        if command == "agree":
            sub.add_argument("--evidence", type=Path, help="unanswerable: evidence-b.yaml")
    args = parser.parse_args(argv)
    settings = Settings()
    configure_logging(settings.log_level, settings.log_dir, settings.log_format)
    try:
        if args.command == "held-out":
            return _held_out(settings, repo)
        return _run(args, repo)
    except SetError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2


def _held_out(settings: Settings, repo: Path) -> int:
    if settings.pg_dsn_app is None:
        raise SetError("SS_PG_DSN_APP is not set")
    with ConnectionPool(settings.pg_dsn_app.get_secret_value(), min_size=1, timeout=5) as pool:
        client = QdrantClient(url=settings.qdrant_url, timeout=10)
        problems = held_out_problems(
            repo, corpus_chunk_ids(partial(load_snapshot_meta, pool), client)
        )
    for problem in problems:
        print(problem)
    return 1 if problems else 0


def _run(args: argparse.Namespace, repo: Path) -> int:
    if args.command == "check":
        return _check(repo, args.at_s5, args.at_s10)
    if args.command == "record":
        blocks = recorded(repo, args.set, args.stage, args.sha256)
        if len(blocks) != 1:
            found = f"several ({len(blocks)})" if blocks else "none"
            print(f"{args.set} {args.stage}: one block needed, found {found}", file=sys.stderr)
            return 1
        print(blocks[0], end="")
        return 0
    if args.command == "evidence":
        return _evidence(repo, args.set, args.stage, args.chunks)
    if args.command == "unanswerable":
        return _unanswerable(repo, args)
    path = repo / args.file
    if args.command == "blind":
        seed = args.seed if args.seed is not None else random.SystemRandom().randrange(2**32)
        copy, mapping = blind_copy(repo, args.set, path, seed)
        _write(repo / args.copy, copy)
        _write(repo / args.mapping, mapping)
        print(f"{len(copy['items'])} items, seed {seed}: copy {args.copy}, mapping {args.mapping}")
        return 0
    if args.command == "agree":
        unlabelled = _inabilities(repo, args.set, args.evidence)
        result = relabel_agreement(
            repo, args.set, path, _yaml(repo / args.copy), _yaml(repo / args.mapping), unlabelled
        )
        verdict = "PASS" if result.passed else "FAIL"
        print(f"{args.set}: {result.agree} of {result.total} agree ({result.percent}): {verdict}")
        if result.empty is not None:
            print(f"no supporting chunk: {result.empty}")
        if result.unlabelled is not None:
            print(f"could not label: {result.unlabelled}")
        print("disagreements: " + (", ".join(result.disagree) or "none"))
        return 0 if result.passed else 1
    return _dups(repo, args.set, path)


def _check(repo: Path, at_s5: str | None, at_s10: str | None) -> int:
    cross = cross_set(repo)
    problems = check(repo, cross)
    for problem in problems:
        print(problem)
    print(cross.coverage)
    name = at_s5 or at_s10
    if name is None:
        return 1 if problems else 0
    stage: Stage = "S5" if at_s5 else "S10"
    try:
        refusal = gate(repo, name, stage, cross, problems)
    except SetError as exc:
        refusal = f"FAIL: {exc}"
    result = f"{refusal}; nothing recorded" if refusal else "PASS, recorded"
    logger.info("gate %s %s: %s", stage, name, result)
    print(f"gate {stage} {name}: {result}")  # last, so it is the line seen
    return 1 if refusal else 0


def _dups(repo: Path, name: str, path: Path) -> int:
    items = load(name, path).items
    lines = [f"within: exact {a} {b}" for a, b in exact_pairs(items)]
    lines += [f"within: near {a} {b} {s:.2f}" for a, b, s in near_pairs(items)]
    cross: list[tuple[str, str]] = []
    if name in CALIBRATION:
        calibration = load(name, repo / CALIBRATION[name]).items
        cross = exact_pairs(items, calibration)
        lines += [f"calibration: exact {a} {b}" for a, b in cross]
        near = near_pairs(items, calibration)
        lines += [f"calibration: near {a} {b} {s:.2f}" for a, b, s in near]
        if KINDS[name] == "retrieval":
            lines += [f"calibration: same gold {a} {b}" for a, b in same_gold(items, calibration)]
    for line in lines:
        print(line)
    logger.info("dups: %d line(s), %d exact across calibration", len(lines), len(cross))
    return 1 if cross else 0


if __name__ == "__main__":
    raise SystemExit(main())
