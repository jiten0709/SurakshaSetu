"""`python -m surakshasetu_ingest ingest|verify|chunks|bakeoff-embed` (make kb-ingest, kb-verify,
kb-chunks, bakeoff-embed).

chunks lists the approved chunk ids and breadcrumbs without indexing anything, so golden sets can be
relabelled deliberately after a content change. With `--collection C --out FILE` it writes that
collection's approved chunks, text included, to a new file instead, and prints only counts and
hashes: what EF-2c.2's annotation quotes from and `eval.sets evidence` checks.
bakeoff-embed is Step 12's embedder comparison.
"""

import argparse
import hashlib
import json
import logging
from collections.abc import Sequence
from pathlib import Path

from dagster import materialize

from surakshasetu.crypto.jcs import sha256_hex
from surakshasetu.kb.payload import COLLECTIONS, KbPayload
from surakshasetu.logging import configure_logging
from surakshasetu_ingest import assets
from surakshasetu_ingest.bakeoff import bakeoff_embed
from surakshasetu_ingest.verify import verify

logger = logging.getLogger("surakshasetu.kb.main")


def _export(payloads: Sequence[KbPayload], collection: str, out: Path) -> None:
    chunks = [p for p in payloads if p.domain == collection]
    if not chunks:
        raise SystemExit(f"{collection}: no approved chunks")
    fields = {"chunk_id", "doc_id", "section_id", "section_path", "text"}
    body = {
        "collection": collection,
        "snapshot_id": chunks[0].snapshot_id,
        "chunks": [p.model_dump(include=fields) for p in chunks],
    }
    data = (json.dumps(body, ensure_ascii=False, indent=1) + "\n").encode()
    with out.open("xb") as file:  # never over an existing export
        file.write(data)
    print(f"{collection}: {len(chunks)} chunks from {len({p.doc_id for p in chunks})} documents")
    print(f"sha256 {out.name}: {hashlib.sha256(data).hexdigest()}")
    # The value ingestion records as the snapshot's meta.chunks_sha256.
    print(f"chunks_sha256: {sha256_hex(sorted(p.chunk_id for p in chunks))}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m surakshasetu_ingest")
    parser.add_argument("command", choices=["ingest", "verify", "chunks", "bakeoff-embed"])
    parser.add_argument("--collection", choices=COLLECTIONS, help="chunks: export this collection")
    parser.add_argument("--out", type=Path, help="chunks: a new file, outside the repository")
    args = parser.parse_args(argv)
    command = args.command
    out: Path | None = args.out
    if (args.collection is None) != (out is None):
        parser.error("--collection and --out go together")
    if out is not None:
        if command != "chunks":
            parser.error("--collection and --out are only for chunks")
        if not out.is_absolute() or out.resolve().is_relative_to(assets.REPO):
            parser.error("--out must be an absolute path outside the repository")
        if out.exists():
            parser.error("--out exists: an export is never overwritten")
    settings = assets.IngestSettings()
    configure_logging(settings.log_level, settings.log_dir, settings.log_format)
    if command == "bakeoff-embed":
        return bakeoff_embed(settings)
    kb = assets.Kb()
    if command == "verify":
        return 1 if verify(kb, settings) else 0
    if command == "ingest":
        materialize(assets.ASSETS, resources={"kb": kb})
        return 0
    result = materialize(assets.ASSETS[:5], resources={"kb": kb})  # through the review gate
    payloads = result.output_for_node("approved").items
    if out is not None:
        _export(payloads, args.collection, out)
        return 0
    for payload in payloads:
        logger.info("%s  %s", payload.chunk_id, " › ".join(payload.section_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
