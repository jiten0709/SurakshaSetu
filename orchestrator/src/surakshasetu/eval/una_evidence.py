"""EF-2c.2 Plan B (owner, 2026-12-26): the evidence and adjudication checks of the unanswerable v1
set, as pure functions over parsed files. The approved plan, its formats and its rules are in
content/eval/annotation/unanswerable/tooling-plan.md; "§" below is that plan's. eval/sets.py reads
the files, runs the stages and prints.

What this shows is mechanical: every required field and document is there, every quote is in the
chunk it cites, and labels, rulings, outcomes and counts follow from what was recorded. It never
shows that a label or ruling is correct, that a quote supports an answer, that a document was read,
that two chunks needed a `why`, or that a reason is true: only that it isn't blank.

Messages name an item, a position and a fixed reason. They never hold a question, quote, chunk id,
document id, label or reason. Nothing here reads a file or logs."""

import re
from collections.abc import Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from surakshasetu.eval import evidence
from surakshasetu.eval.evidence import BlindId, Citation, EvidenceError
from surakshasetu.kb.golden import (
    HeldOutUnanswerableQuestion,
    HeldOutUnanswerableSet,
    SnapshotIds,
    UnanswerableLabel,
)
from surakshasetu.kb.payload import Collection

FLOOR = 10  # items labelled `unanswerable`, at least, after adjudication: a ruling, not a setting
REMOVED_RULES = frozenset({"UNA-P4"})  # the guideline still names it, as removed
WRONG_SNAPSHOTS = "snapshot_ids are not the approved snapshots"
# §7's two fixed reasons. If either adjudicator is undecided, the first applies.
UNDECIDED = "an adjudicator was undecided"
DIFFER = "the adjudicators' rulings differ"

Decision = Literal["supports", "no_support", "undecided"]
WholeRuling = Literal["answerable", "unanswerable", "undecided"]


# --- the files ------------------------------------------------------------------------------------
class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Document(_Strict):
    decision: Decision
    why: str | None = None
    chunks: list[Citation] = []


class CannotLabel(_Strict):
    reason: str


class ItemEvidence(_Strict):
    id: str
    question: str
    cannot_label: CannotLabel | None = None  # pass B only, only when the label is left out
    documents: dict[str, Document]


class Evidence(_Strict):
    """evidence-a.yaml, evidence-b.yaml and omission-check.yaml (§3)."""

    set: str
    version: Literal["v1"]
    stage: Literal["A", "B", "omission"]
    snapshot_ids: SnapshotIds
    items: list[ItemEvidence]


class RelabelledItem(_Strict):
    id: BlindId
    language: str
    question: str
    label: UnanswerableLabel | None = None  # None only when the key is left out

    @model_validator(mode="after")
    def _finished(self) -> Self:
        if self.label is None and "label" in self.model_fields_set:
            raise ValueError("a null label is unfinished")
        return self


class Relabel(_Strict):
    set: str
    seed: int
    label: Literal["label"]
    snapshot_ids: SnapshotIds
    items: list[RelabelledItem]


class Proposal(_Strict):
    id: str
    question: str
    agreed: list[str]
    disputed: list[str]


class Proposals(_Strict):
    """What each adjudicator receives (§5). It never says why an item is here."""

    set: str
    version: Literal["v1"]
    items: list[Proposal]


class RuledChunk(_Strict):
    chunk_id: str
    decision: Decision
    rule: str | None = None
    quotes: list[str] = []
    why: str | None = None


class RuledDocument(_Strict):
    decision: Decision
    why: str | None = None
    chunks: list[RuledChunk] = []


class Ruling(_Strict):
    ruling: WholeRuling
    rationale: str | None = None
    documents: dict[str, RuledDocument]


class RuledItem(Ruling):
    id: str
    question: str


class Rulings(_Strict):
    """One adjudicator's own file (§6)."""

    set: str
    version: Literal["v1"]
    adjudicator: Literal[1, 2]
    snapshot_ids: SnapshotIds
    items: list[RuledItem]


class AdjudicatedItem(_Strict):
    id: str
    adjudicator_1: Ruling
    adjudicator_2: Ruling
    outcome: Literal["labelled", "excluded"]
    label: UnanswerableLabel | None = None
    reason: str | None = None


class Adjudication(_Strict):
    set: str
    version: Literal["v1"]
    snapshot_ids: SnapshotIds
    dropped_before_l: list[str]
    corrections: dict[str, str]  # item id -> the exact wording the owner approved
    items: list[AdjudicatedItem]


FIELDS = evidence.FIELDS | {
    field
    for model in (
        *(Document, CannotLabel, ItemEvidence, Evidence, RelabelledItem, Relabel),
        *(Proposal, Proposals, RuledChunk, RuledDocument, Ruling, RuledItem, Rulings),
        *(AdjudicatedItem, Adjudication, HeldOutUnanswerableSet, HeldOutUnanswerableQuestion),
    )
    for field in model.model_fields
}


def parse[M: BaseModel](model: type[M], raw: Any) -> M:
    """evidence.parse with this set's fields: any other key, such as a document id, is `?`."""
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


@dataclass(frozen=True)
class Corpus(evidence.Corpus):
    """The three collections' exports as one corpus. `snapshot_ids` replaces `snapshot_id`."""

    snapshot_ids: dict[Collection, str]


def merge(parts: Mapping[Collection, evidence.Corpus]) -> Corpus:
    return Corpus(
        snapshot_id="",
        documents=frozenset().union(*(p.documents for p in parts.values())),
        chunks={i: c for p in parts.values() for i, c in p.chunks.items()},
        snapshot_ids={name: p.snapshot_id for name, p in parts.items()},
    )


# --- one answer for the whole question (§2) -------------------------------------------------------
def answer(decisions: Iterable[Decision]) -> UnanswerableLabel | None:
    """The document decisions' result, or None when the question isn't decided."""
    given = set(decisions)
    if "supports" in given:
        return "answerable"
    return "unanswerable" if given == {"no_support"} else None


# --- the passes' and the omission check's evidence (§3) -------------------------------------------
def selected(item: ItemEvidence) -> set[str]:
    """The supporting chunks. An undecided chunk isn't a selected one."""
    return {c.chunk_id for d in item.documents.values() if d.decision == "supports"
            for c in d.chunks}  # fmt: skip


def _blank(text: str | None) -> bool:
    return not (text or "").strip()


def _covered(documents: AbstractSet[str], corpus: Corpus) -> list[str]:
    found = []
    if missing := len(corpus.documents - documents):
        found.append(f"{missing} approved document(s) without a decision")
    if extra := len(documents - corpus.documents):
        found.append(f"{extra} document(s) not approved")
    return found


def _under(doc: str, chunk: str, corpus: Corpus, seen: set[str]) -> list[str]:
    """A chunk listed under another document, or already listed for this item."""
    found = []
    if chunk in corpus.chunks and corpus.chunks[chunk].doc_id != doc:
        found.append("chunk belongs to another document")
    if chunk in seen:
        found.append("chunk cited twice")
    seen.add(chunk)
    return found


def problems(
    given: Evidence,
    questions: Mapping[str, str],
    corpus: Corpus,
    rules: AbstractSet[str],
    *,
    labels: Mapping[str, UnanswerableLabel | None] | None = None,
    chosen: Mapping[str, AbstractSet[str]] | None = None,
) -> list[str]:
    """Every defect of one evidence file against its `questions` (id to text). The passes give
    `labels` (None: left out); the omission check gives `chosen`, the chunks a pass selected."""
    found = [] if given.snapshot_ids == corpus.snapshot_ids else [WRONG_SNAPSHOTS]
    seen: set[str] = set()
    for position, item in enumerate(given.items, 1):
        if item.id not in questions:
            found.append(f"item {position}: not an item of the labels")
            continue
        if item.id in seen:
            found.append(f"{item.id}: listed twice")
            continue
        seen.add(item.id)
        own = _item(given.stage, item, corpus, rules)
        if item.question != questions[item.id]:
            own.append("question text differs from the labels'")
        if labels is not None:
            own += _label(item, labels[item.id])
        if chosen is not None and chosen[item.id] & selected(item):
            own.append("a finding is a chunk a pass selected")
        found += [f"{item.id}: {p}" for p in own]
    return found + [f"{i}: no evidence" for i in sorted(set(questions) - seen)]


def _item(stage: str, item: ItemEvidence, corpus: Corpus, rules: AbstractSet[str]) -> list[str]:
    found = _covered(item.documents.keys(), corpus)
    if stage != "B" and "cannot_label" in item.model_fields_set:
        found.append("cannot_label is only for pass B")
    n = 0
    seen: set[str] = set()
    for doc, d in item.documents.items():
        why = "why" in d.model_fields_set
        if d.decision == "no_support":
            if d.chunks or why:
                found.append("a chunk or a why under no_support")
        else:
            if not d.chunks:
                found.append(f"{d.decision} without a chunk")
            if (why or d.decision == "undecided") and _blank(d.why):
                found.append(f"{d.decision} with no why, or a blank one")
        if d.decision == "undecided" and stage == "omission":
            found.append("undecided in the omission check: the work stops for the owner")
        for c in d.chunks:
            n += 1
            wrong = evidence._quotes(c.chunk_id, c.rule, c.quotes, corpus, rules)
            wrong += _under(doc, c.chunk_id, corpus, seen)
            found += [f"evidence {n}: {w}" for w in wrong]
    return found


def _label(item: ItemEvidence, label: UnanswerableLabel | None) -> list[str]:
    """The recorded label, or pass B's recorded inability, against the document decisions."""
    decisions = {d.decision for d in item.documents.values()}
    found = []
    if "cannot_label" in item.model_fields_set:
        if item.cannot_label is None or _blank(item.cannot_label.reason):
            found.append("cannot_label without a reason")
        if label is not None:
            found.append("cannot_label beside a label")
        if "supports" in decisions:
            found.append("cannot_label beside a supports")
        elif "undecided" not in decisions:
            found.append("cannot_label, and no document is undecided")
    elif label is None:
        found.append("no label, and no cannot_label")
    if label is not None and answer(decisions) != label:
        found.append("the label does not follow from the documents")
    return found


# --- what goes to adjudication (§4, §5) -----------------------------------------------------------
@dataclass(frozen=True)
class Passes:
    """Both passes and the omission check, joined on item ids."""

    first: dict[str, UnanswerableLabel]
    second: dict[str, UnanswerableLabel | None]  # None: pass B recorded an inability
    chosen_a: dict[str, set[str]]
    chosen_b: dict[str, set[str]]
    omission: dict[str, set[str]]


def propose(passes: Passes, questions: Mapping[str, str]) -> list[Proposal]:
    """The items to adjudicate: the labels differ (an inability does), or the omission check found a
    chunk. Two `answerable` labels on different chunks agree. Ordered by id, chunks sorted, so no
    order says which pass chose what."""
    return [
        Proposal(
            id=i,
            question=questions[i],
            agreed=sorted(passes.chosen_a[i] & passes.chosen_b[i]),
            disputed=sorted((passes.chosen_a[i] ^ passes.chosen_b[i]) | passes.omission[i]),
        )
        for i in sorted(passes.first)
        if passes.first[i] != passes.second[i] or passes.omission[i]
    ]


# --- one adjudicator's file (§6) ------------------------------------------------------------------
def ruling_problems(
    rulings: Rulings, proposals: list[Proposal], corpus: Corpus, rules: AbstractSet[str]
) -> list[str]:
    found = [] if rulings.snapshot_ids == corpus.snapshot_ids else [WRONG_SNAPSHOTS]
    listed = {p.id: p for p in proposals}
    seen: set[str] = set()
    for position, item in enumerate(rulings.items, 1):
        if item.id not in listed:
            found.append(f"item {position}: not an item of the proposals")
            continue
        if item.id in seen:
            found.append(f"{item.id}: listed twice")
            continue
        seen.add(item.id)
        proposal = listed[item.id]
        own = _ruling(item, {*proposal.agreed, *proposal.disputed}, corpus, rules)
        if item.question != proposal.question:
            own.append("question text differs from the proposals'")
        found += [f"{item.id}: {p}" for p in own]
    return found + [f"{i}: no ruling" for i in sorted(set(listed) - seen)]


def _ruling(
    item: Ruling, listed: AbstractSet[str], corpus: Corpus, rules: AbstractSet[str]
) -> list[str]:
    found = _covered(item.documents.keys(), corpus)
    if _blank(item.rationale):
        found.append("no rationale")
    seen: set[str] = set()
    for n, (doc, d) in enumerate(item.documents.items(), 1):
        wrong = ["no why"] if _blank(d.why) else []
        for m, c in enumerate(d.chunks, 1):
            own = _ruled_chunk(c, corpus, rules) + _under(doc, c.chunk_id, corpus, seen)
            wrong += [f"chunk {m}: {w}" for w in own]
        # Any `supports` wins, then any `undecided`; no chunk at all is `no_support`.
        chunks = {c.decision for c in d.chunks}
        follows = next((x for x in ("supports", "undecided") if x in chunks), "no_support")
        if d.decision != follows:
            wrong.append("its decision does not follow from its chunks")
        found += [f"document {n}: {w}" for w in wrong]
    if missing := len(listed - seen):
        found.append(f"{missing} listed chunk(s) without a decision")
    if item.ruling != (answer(d.decision for d in item.documents.values()) or "undecided"):
        found.append("the ruling does not follow from the documents")
    return found


def _ruled_chunk(c: RuledChunk, corpus: Corpus, rules: AbstractSet[str]) -> list[str]:
    if c.decision == "no_support":
        found = [] if c.chunk_id in corpus.chunks else ["chunk not in the export"]
        if c.model_fields_set & {"rule", "quotes"}:
            found.append("a rule or quote without support")
    else:
        found = evidence._quotes(c.chunk_id, c.rule, c.quotes, corpus, rules)
    if c.decision == "supports":
        if "why" in c.model_fields_set:
            found.append("a why on a supporting chunk: it belongs to the document")
    elif _blank(c.why):
        found.append("no why")
    return found


# --- from two rulings to a label (§7) -------------------------------------------------------------
Outcome = tuple[Literal["labelled", "excluded"], UnanswerableLabel | None, str | None]


def settle(one: WholeRuling, two: WholeRuling) -> Outcome:
    """The outcome, then its label or its fixed reason."""
    if one == "undecided" or two == "undecided":
        return "excluded", None, UNDECIDED
    return ("labelled", one, None) if one == two else ("excluded", None, DIFFER)


@dataclass(frozen=True)
class Settled:
    labels: dict[str, UnanswerableLabel]  # every item that stays
    excluded: list[str]
    problems: list[str]


def adjudicate(
    passes: Passes,
    questions: Mapping[str, str],
    pair: tuple[Rulings, Rulings] | None,
    adjudication: Adjudication,
    corpus: Corpus,
    neutral: re.Pattern[str],
) -> Settled:
    """The final labels, from the passes and the two frozen files (already checked) alone; None when
    nothing needed adjudication. adjudication.yaml is compared with them, never used."""
    found = [] if adjudication.snapshot_ids == corpus.snapshot_ids else [WRONG_SNAPSHOTS]
    one, two = ({i.id: i for i in r.items} for r in pair) if pair else ({}, {})
    labels = dict(passes.first)
    excluded = []
    for i in sorted(one):
        _, label, _ = settle(one[i].ruling, two[i].ruling)
        if label is None:
            excluded.append(i)
            del labels[i]
        else:
            labels[i] = label
    seen: set[str] = set()
    for position, item in enumerate(adjudication.items, 1):
        if item.id not in one:
            found.append(f"item {position}: not an adjudicated item")
            continue
        if item.id in seen:
            found.append(f"{item.id}: listed twice")
            continue
        seen.add(item.id)
        for who, copied, frozen in (
            (1, item.adjudicator_1, one[item.id]),
            (2, item.adjudicator_2, two[item.id]),
        ):
            own = frozen.model_dump(exclude={"id", "question"}, exclude_unset=True)
            if copied.model_dump(exclude_unset=True) != own:
                found.append(f"{item.id}: adjudicator {who}'s ruling differs from the frozen file")
        outcome = settle(one[item.id].ruling, two[item.id].ruling)
        for field, derived in zip(("outcome", "label", "reason"), outcome, strict=True):
            if getattr(item, field) != derived:
                found.append(f"{item.id}: its {field} is not the derived one")
    found += [f"{i}: adjudicated, and is not listed" for i in sorted(set(one) - seen)]
    found += evidence.limit_problems(
        adjudication.dropped_before_l, excluded, passes.first.keys(), neutral
    )
    if (n := sum(label == "unanswerable" for label in labels.values())) < FLOOR:
        found.append(f"the floor: {n} item(s), not at least {FLOOR}")
    # §8.5: after S6 a correction repeats S7, so the first labels already carry the approved words.
    for n, (i, words) in enumerate(adjudication.corrections.items(), 1):
        if i not in questions:
            found.append(f"correction {n}: not an item of the first labels")
        elif questions[i] != words:
            found.append(f"{i}: the first labels do not have the approved wording")
    return Settled(labels, excluded, found)


# --- the changed set file (§9, `final`) -----------------------------------------------------------
def set_file_problems(
    labels: Mapping[str, UnanswerableLabel],
    first: HeldOutUnanswerableSet,
    current: HeldOutUnanswerableSet,
) -> list[str]:
    """Exactly the derived items and labels, and nothing else changed from the first labels. Any
    different wording is refused: it was changed after the blind copy, which §8.5 answers with a
    repeat, never with an entry in adjudication.yaml."""
    found = []
    before = {q.id: q for q in first.questions}
    for q in current.questions:
        if q.id not in labels:
            found.append(f"{q.id}: not a derived item")
            continue
        if q.label != labels[q.id]:
            found.append(f"{q.id}: its label is not the derived one")
        if q.question != before[q.id].question:
            found.append(f"{q.id}: question text changed after the blind copy (plan §8.5)")
        if q.language != before[q.id].language:
            found.append(f"{q.id}: language changed")
    now = [q.id for q in current.questions]
    kept = [q.id for q in first.questions if q.id in labels]
    found += [f"{i}: missing" for i in kept if i not in now]
    if not found and now != kept:
        found.append("the items are in another order")
    return found
