"""The golden sets (content/golden, TDD §7.4): what kb-verify checks against an index and what the
retrieval metrics (Step 12) score. Gold ids are chunk ids of the snapshot each file names."""

from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from surakshasetu.kb.manifest import check_snapshot_prefix
from surakshasetu.kb.payload import COLLECTIONS, Collection

Language = Literal["en", "hi", "hi-Latn"]


def _all_three(ids: dict[Collection, str]) -> dict[Collection, str]:
    if set(ids) != set(COLLECTIONS):
        raise ValueError(f"needs exactly {', '.join(COLLECTIONS)}")
    for collection, snapshot_id in ids.items():
        check_snapshot_prefix(collection, snapshot_id)
    return ids


SnapshotIds = Annotated[dict[Collection, str], AfterValidator(_all_three)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GoldenQuestion(_Strict):
    id: str
    question: str
    language: Language
    gold_chunk_ids: list[str] = Field(min_length=1)


class GoldenSet(_Strict):
    collection: Collection
    snapshot_id: str  # the snapshot the gold ids were read from
    questions: list[GoldenQuestion]


class UnanswerableQuestion(_Strict):
    id: str
    question: str
    language: Language


class UnanswerableSet(_Strict):
    questions: list[UnanswerableQuestion]


# D-7 (owner, 2026-12-13): the whole question's label over the three pinned snapshots. Held-out
# files only (content/eval/sets/unanswerable/v<N>/); the calibration file above has no label.
UnanswerableLabel = Literal["answerable", "unanswerable"]


class HeldOutUnanswerableQuestion(UnanswerableQuestion):
    label: UnanswerableLabel


class HeldOutUnanswerableSet(_Strict):
    snapshot_ids: SnapshotIds
    questions: list[HeldOutUnanswerableQuestion]


def load_golden(path: Path) -> GoldenSet:
    return GoldenSet.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def load_unanswerable(path: Path) -> UnanswerableSet:
    return UnanswerableSet.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
