"""EF-2c.2 Plan D (owner, 2026-12-23): the evidence checks of the three v1 retrieval sets, as pure
functions over parsed files. eval/sets.py reads the files, runs the stages and prints.

What this shows is mechanical: a quote is in the chunk it cites, every approved document has a
decision, both adjudicators ruled wherever they had to, and the final labels follow from the
recorded rulings. It never shows that a label is correct: whether a quote answers the question, a
chunk was missed, or an adjudicator's parts cover the whole question stays a judgement.

Messages name an item, a position and a fixed reason. They never hold a question, quote, chunk id,
document id or reason, so a caller may print them. Nothing here reads a file or logs."""

import re
from collections import Counter
from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from typing import Annotated, Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError

from surakshasetu.kb.golden import GoldenQuestion, GoldenSet
from surakshasetu.kb.manifest import Manifest
from surakshasetu.kb.payload import chunk_id, content_sha256

# R-3 amendment 1, clause 9 (PD-7): rulings of the owner, not settings.
TARGET = 40  # items, at least, at first labelling
EXCLUSION_LIMIT = 4  # per set: drops before first labelling and exclusions at adjudication together
WRONG_SNAPSHOT = "snapshot_id is not the approved snapshot"


class EvidenceError(ValueError):
    """A file that can't be used. The message never holds the file's content."""


# --- the files ------------------------------------------------------------------------------------
class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Chunk(_Strict):
    chunk_id: str
    doc_id: str
    section_id: str
    section_path: list[str]
    text: str


class Export(_Strict):
    """`make kb-chunks ARGS="--collection <c> --out <file>"`."""

    collection: str
    snapshot_id: str
    chunks: list[Chunk]


class Citation(_Strict):
    chunk_id: str
    rule: str
    quotes: list[str]


class Document(_Strict):
    decision: Literal["supports", "no_support", "out_of_scope"]
    chunks: list[Citation] = []


class ItemEvidence(_Strict):
    id: str
    question: str
    unsupported_part: StrictBool | None = None  # pass B only, and required there (PD-5)
    documents: dict[str, Document]


class Evidence(_Strict):
    set: str
    version: Literal["v1"]
    stage: Literal["A", "B", "omission"]
    snapshot_id: str
    items: list[ItemEvidence]


class Part(_Strict):
    assessment: Literal["supported", "unsupported", "undecided"]
    evidence: list[Citation] = []
    reason: str | None = None


class Ruling(_Strict):
    ruling: Literal["supports", "no_support", "undecided"]
    rule: str | None = None
    quotes: list[str] = []
    reason: str | None = None


class Adjudicator(_Strict):
    parts: list[Part]
    chunks: dict[str, Ruling]


class AdjudicatedItem(_Strict):
    id: str
    adjudicator_1: Adjudicator
    adjudicator_2: Adjudicator
    outcome: Literal["labelled", "excluded"]
    reason: str | None = None


class Adjudication(_Strict):
    set: str
    version: Literal["v1"]
    snapshot_id: str
    dropped_before_l: list[str]
    corrections: dict[str, str]
    items: list[AdjudicatedItem]


BlindId = Annotated[str, Field(pattern=r"^b-[0-9]{4}$")]


class RelabelledItem(_Strict):
    id: BlindId
    language: str
    question: str
    gold_chunk_ids: list[str]  # [] records that no chunk supports the question (O-4)


class Relabel(_Strict):
    set: str
    seed: int
    label: Literal["gold_chunk_ids"]
    snapshot_id: str
    items: list[RelabelledItem]


class BlindMapping(_Strict):
    set: str
    source: str
    source_sha256: str
    seed: int
    ids: dict[BlindId, str]


FIELDS = {
    field
    for model in (
        *(Chunk, Export, Citation, Document, ItemEvidence, Evidence, Part, Ruling, Adjudicator),
        *(AdjudicatedItem, Adjudication, RelabelledItem, Relabel, BlindMapping),
        *(GoldenSet, GoldenQuestion),
    )
    for field in model.model_fields
}


class _UniqueKeys(yaml.SafeLoader):
    """yaml.safe_load, except that a key used twice fails. SafeLoader keeps the last one, which
    could drop a decision or a ruling without a word."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        keys = Counter((k.tag, k.value) for k, _ in node.value if isinstance(k, yaml.ScalarNode))
        if any(n > 1 for n in keys.values()):
            raise EvidenceError("a key is used twice")
        return super().construct_mapping(node, deep)


def load_yaml(text: str) -> Any:
    try:
        return yaml.load(text, Loader=_UniqueKeys)  # noqa: S506 (a SafeLoader)
    except EvidenceError:
        raise
    except (yaml.YAMLError, ValueError, KeyError, IndexError, AttributeError):
        # PyYAML raises the last three for a value its explicit tag can't hold, such as `!!bool x`.
        # Any of these messages can quote the file.
        raise EvidenceError("malformed YAML") from None


def parse[M: BaseModel](model: type[M], raw: Any) -> M:
    """`raw` as `model`. An error names known fields and list positions only: any other key, such
    as a chunk or document id, is shown as `?`."""
    try:
        return model.model_validate(raw)
    except ValidationError as exc:
        raise EvidenceError(
            "; ".join(
                f"{'.'.join(_place(p) for p in e['loc']) or 'the file'}: {e['msg']}"
                for e in exc.errors(include_input=False, include_context=False, include_url=False)
            )
        ) from None


def _place(part: int | str) -> str:
    return str(part) if isinstance(part, int) or part in FIELDS else "?"


# --- the export, the source of truth for quotes (PD-1) --------------------------------------------
@dataclass(frozen=True)
class Corpus:
    snapshot_id: str  # the approved snapshot
    documents: frozenset[str]  # the collection's approved documents
    chunks: dict[str, Chunk]


def load_corpus(raw: Any, collection: str, manifest: Manifest) -> Corpus:
    """The export, once every chunk id follows from its own text and place, and the documents and
    snapshot are those the review manifest approves for the collection."""
    export = parse(Export, raw)
    if export.collection != collection:
        raise EvidenceError("for another collection")
    release = {str(c): r for c, r in manifest.snapshots.items()}.get(collection)
    if release is None or export.snapshot_id != release.snapshot_id:
        raise EvidenceError(WRONG_SNAPSHOT)
    chunks: dict[str, Chunk] = {}
    for n, chunk in enumerate(export.chunks, 1):
        own = chunk_id(collection, chunk.doc_id, chunk.section_id, content_sha256(chunk.text))
        if chunk.chunk_id != own:
            raise EvidenceError(f"chunk {n}: its id does not match its document, section and text")
        if chunk.chunk_id in chunks:
            raise EvidenceError(f"chunk {n}: listed twice")
        chunks[chunk.chunk_id] = chunk
    approved = {
        d.doc_id
        for d in manifest.documents
        if d.collection == collection and d.status == "approved"
    }
    if {c.doc_id for c in chunks.values()} != approved:
        raise EvidenceError("its documents are not the approved ones")
    return Corpus(export.snapshot_id, frozenset(approved), chunks)


def rule_ids(guideline: str, prefix: str) -> set[str]:
    """The rules a guideline names, such as TAX-P1."""
    return set(re.findall(rf"\b{re.escape(prefix)}-P[0-9]+\b", guideline))


# --- one evidence file ----------------------------------------------------------------------------
def _quotes(
    chunk: str, rule: str | None, quotes: list[str], corpus: Corpus, rules: AbstractSet[str]
) -> list[str]:
    """What is wrong with a citation: an unknown rule or chunk, or a quote that is not a continuous
    run of the chunk's text. Only runs of whitespace count as equal."""
    found = [] if rule in rules else ["rule not in the guideline"]
    if not quotes:
        found.append("no quote")
    if any(not q.strip() for q in quotes):
        found.append("blank quote")
    if chunk not in corpus.chunks:
        return [*found, "chunk not in the export"]
    text = " ".join(corpus.chunks[chunk].text.split())
    if any(" ".join(q.split()) not in text for q in quotes):
        found.append("quote not in its chunk")
    return found


def cited(item: ItemEvidence) -> list[str]:
    return [c.chunk_id for d in item.documents.values() for c in d.chunks]


def problems(
    evidence: Evidence,
    questions: Mapping[str, str],
    corpus: Corpus,
    rules: AbstractSet[str],
    *,
    labels: Mapping[str, list[str]] | None = None,
    selected: Mapping[str, AbstractSet[str]] | None = None,
) -> list[str]:
    """Every defect of one evidence file against its label file's `questions` (id to text). Passes A
    and B give `labels`, which the cited chunks must equal; the omission check gives `selected`, the
    chunks a pass chose, none of which may be a finding."""
    found = [] if evidence.snapshot_id == corpus.snapshot_id else [WRONG_SNAPSHOT]
    seen: set[str] = set()
    for position, item in enumerate(evidence.items, 1):
        if item.id not in questions:
            found.append(f"item {position}: not an item of the labels")
            continue
        if item.id in seen:
            found.append(f"{item.id}: listed twice")
            continue
        seen.add(item.id)
        own = _item(evidence, item, corpus, rules)
        if item.question != questions[item.id]:
            own.append("question text differs from the labels'")
        chunks = cited(item)
        if labels is not None and sorted(chunks) != sorted(labels[item.id]):
            own.append("evidence chunks differ from the label")
        if selected is not None and selected[item.id] & set(chunks):
            own.append("a finding is a chunk a pass chose")
        found += [f"{item.id}{'' if p.startswith('evidence ') else ':'} {p}" for p in own]
    return found + [f"{i}: no evidence" for i in sorted(set(questions) - seen)]


def _item(
    evidence: Evidence, item: ItemEvidence, corpus: Corpus, rules: AbstractSet[str]
) -> list[str]:
    found = []
    if evidence.stage == "B":
        if item.unsupported_part is None:
            found.append("unsupported_part is missing")
    elif "unsupported_part" in item.model_fields_set:
        found.append("unsupported_part is only for pass B")
    if missing := len(corpus.documents - set(item.documents)):
        found.append(f"{missing} approved document(s) without a decision")
    if extra := len(set(item.documents) - corpus.documents):
        found.append(f"{extra} document(s) not approved in this collection")
    n = 0
    seen: set[str] = set()
    for doc, decided in item.documents.items():
        if decided.decision == "supports" and not decided.chunks:
            found.append("supports without a chunk")
        if decided.decision != "supports" and decided.chunks:
            found.append("a chunk under no_support or out_of_scope")
        if decided.decision == "out_of_scope" and evidence.set != "retrieval-product":
            found.append("out_of_scope is only for retrieval-product")  # PROD-P8 (PD-3)
        for c in decided.chunks:
            n += 1
            wrong = _quotes(c.chunk_id, c.rule, c.quotes, corpus, rules)
            if c.chunk_id in corpus.chunks and corpus.chunks[c.chunk_id].doc_id != doc:
                wrong.append("chunk belongs to another document")
            if c.chunk_id in seen:
                wrong.append("chunk cited twice")
            seen.add(c.chunk_id)
            found += [f"evidence {n}: {w}" for w in wrong]
    return found


# --- adjudication (PD-2, PD-5, PD-6) --------------------------------------------------------------
Chosen = Mapping[str, AbstractSet[str]]  # item id -> chunk ids


def to_adjudicate(
    first: Chosen, second: Chosen, omission: Chosen, flagged: AbstractSet[str]
) -> dict[str, set[str]]:
    """The items to adjudicate, each with its disputed chunks: those only one pass chose, and the
    omission findings. An item pass B flagged is here even when nothing is disputed (PD-5)."""
    disputed = {i: set((first[i] ^ second[i]) | omission[i]) for i in first}
    return {i: chunks for i, chunks in disputed.items() if chunks or i in flagged}


def derive(
    first: Chosen,
    second: Chosen,
    rulings: Mapping[str, Mapping[str, tuple[str, str]]],
    unsupported: AbstractSet[str],
) -> dict[str, set[str] | None]:
    """Every item's final label, from the labels and rulings alone; None when it is excluded. The
    chunks both passes chose stand, with those both adjudicators rule `supports`. An item is
    excluded when two rulings differ or one is undecided, when either adjudicator found a part
    unsupported or undecided (`unsupported`), or when no chunk is left."""
    final: dict[str, set[str] | None] = {}
    for i in first:
        ruled = rulings.get(i, {})
        settled = all(a == b and a != "undecided" for a, b in ruled.values())
        label = set(first[i] & second[i]) | {c for c, (a, _) in ruled.items() if a == "supports"}
        final[i] = label if settled and i not in unsupported and label else None
    return final


@dataclass(frozen=True)
class Settled:
    labels: dict[str, set[str]] | None  # None: the rulings are defective, so nothing was derived
    excluded: list[str]
    problems: list[str]
    part_counts_differ: int = 0  # information: splitting a question is a judgement


def settle(
    first: Chosen,
    second: Chosen,
    disputed: Chosen,
    adjudication: Adjudication,
    corpus: Corpus,
    rules: AbstractSet[str],
) -> Settled:
    """The final labels, if both adjudicators ruled soundly on exactly what needed it. The recorded
    outcome is only compared with the derived one."""
    found = [] if adjudication.snapshot_id == corpus.snapshot_id else [WRONG_SNAPSHOT]
    listed: dict[str, AdjudicatedItem] = {}
    for position, item in enumerate(adjudication.items, 1):
        if item.id not in first:
            found.append(f"item {position}: not an item of the first labels")
        elif item.id in listed:
            found.append(f"{item.id}: listed twice")
        elif item.id not in disputed:
            found.append(f"{item.id}: does not need adjudication")
        else:
            listed[item.id] = item
            agreed = first[item.id] & second[item.id]
            for who, own in enumerate((item.adjudicator_1, item.adjudicator_2), 1):
                found += [
                    f"{item.id} adjudicator {who}: {p}"
                    for p in _adjudicator(own, disputed[item.id], agreed, corpus, rules)
                ]
    found += [
        f"{i}: needs adjudication, and is not listed" for i in sorted(set(disputed) - set(listed))
    ]
    if found:
        return Settled(None, [], found)
    pairs = {i: (item.adjudicator_1, item.adjudicator_2) for i, item in listed.items()}
    derived = derive(
        first,
        second,
        {
            i: {c: (a.chunks[c].ruling, b.chunks[c].ruling) for c in disputed[i]}
            for i, (a, b) in pairs.items()
        },
        {
            i
            for i, pair in pairs.items()
            if any(p.assessment != "supported" for own in pair for p in own.parts)
        },
    )
    for i, item in listed.items():
        outcome = "excluded" if derived[i] is None else "labelled"
        if item.outcome != outcome:
            found.append(f"{i}: recorded {item.outcome}, derived {outcome}")
        elif outcome == "excluded" and not (item.reason or "").strip():
            found.append(f"{i}: excluded without a reason")
    return Settled(
        {i: label for i, label in derived.items() if label is not None},
        sorted(i for i, label in derived.items() if label is None),
        found,
        sum(len(a.parts) != len(b.parts) for a, b in pairs.values()),
    )


def _adjudicator(
    own: Adjudicator,
    disputed: AbstractSet[str],
    agreed: AbstractSet[str],
    corpus: Corpus,
    rules: AbstractSet[str],
) -> list[str]:
    found = []
    if missing := len(disputed - set(own.chunks)):
        found.append(f"{missing} disputed chunk(s) not ruled on")
    if extra := len(set(own.chunks) - disputed):
        found.append(f"{extra} ruling(s) on a chunk not in dispute")
    for n, (chunk, r) in enumerate(own.chunks.items(), 1):
        if r.ruling == "supports":
            wrong = _quotes(chunk, r.rule, r.quotes, corpus, rules)
        else:
            wrong = [] if (r.reason or "").strip() else ["no reason"]
            if r.rule or r.quotes:
                wrong.append("a rule or quote without support")
        found += [f"ruling {n}: {w}" for w in wrong]
    allowed = agreed | {c for c, r in own.chunks.items() if r.ruling == "supports"}
    if not own.parts:
        found.append("no part assessed")
    for n, part in enumerate(own.parts, 1):
        if part.assessment != "supported":
            if not (part.reason or "").strip():
                found.append(f"part {n}: no reason")
            if part.evidence:
                found.append(f"part {n}: evidence without support")
            continue
        if not part.evidence:
            found.append(f"part {n}: supported without evidence")
        for m, c in enumerate(part.evidence, 1):
            wrong = _quotes(c.chunk_id, c.rule, c.quotes, corpus, rules)
            if c.chunk_id not in allowed:
                wrong.append("a chunk neither agreed nor ruled supports")
            found += [f"part {n} evidence {m}: {w}" for w in wrong]
    return found


# --- the limit and the set file (PD-7) ------------------------------------------------------------
def limit_problems(
    dropped: list[str], excluded: list[str], first: AbstractSet[str], neutral: re.Pattern[str]
) -> list[str]:
    """Drops before first labelling and derived exclusions, together, against the one limit."""
    found = []
    for n, i in enumerate(dropped, 1):
        if not neutral.fullmatch(i):
            found.append(f"dropped {n}: not an id of this set")
        elif i in first:
            found.append(f"dropped {n}: still an item of the first labels")
        elif i in dropped[: n - 1]:
            found.append(f"dropped {n}: listed twice")
    if len(dropped) + len(excluded) > EXCLUSION_LIMIT:
        found.append(
            f"{len(dropped)} dropped and {len(excluded)} excluded, not at most {EXCLUSION_LIMIT}"
        )
    return found


def set_file_problems(
    derived: Mapping[str, AbstractSet[str]], first: GoldenSet, current: GoldenSet
) -> list[str]:
    """The current set file against the derived labels: exactly those items, each with exactly its
    chunks. Rewordings are `correction_problems`'."""
    found = []
    now = {q.id: q for q in current.questions}
    for q in current.questions:
        if q.id not in derived:
            found.append(f"{q.id}: not a derived item")
        elif sorted(q.gold_chunk_ids) != sorted(derived[q.id]):
            found.append(f"{q.id}: its label is not the derived one")
    return found + [f"{q.id}: missing" for q in first.questions if q.id in derived.keys() - now]


def correction_problems(
    corrections: Mapping[str, str], first: GoldenSet, current: GoldenSet
) -> list[str]:
    """An item's text is the first labels' unless a correction names it, with a reason (O-5)."""
    before = {q.id: q.question for q in first.questions}
    now = {q.id: q.question for q in current.questions if q.id in before}
    found = [
        f"{i}: question text changed, and is not in corrections"
        for i, text in now.items()
        if text != before[i] and i not in corrections
    ]
    for n, (i, reason) in enumerate(corrections.items(), 1):
        if i not in now:
            found.append(f"correction {n}: not an item of the set")
        elif now[i] == before[i]:
            found.append(f"{i}: a correction that changed nothing")
        elif not reason.strip():
            found.append(f"{i}: a correction without a reason")
    return found
