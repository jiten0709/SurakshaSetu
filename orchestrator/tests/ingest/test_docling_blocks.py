"""The ingest pipeline without the stack: Docling's Markdown output as Blocks, a parse failure that
names its document, and an unavailable embed route that fails the run before anything is indexed."""

import json
from io import BytesIO
from pathlib import Path

import pytest
from dagster import Failure, materialize
from docling.datamodel.base_models import DocumentStream, InputFormat
from docling.document_converter import DocumentConverter

from surakshasetu.eval.evidence import load_corpus
from surakshasetu.kb.chunker import Block
from surakshasetu_ingest import __main__ as cli
from surakshasetu_ingest import assets

MARKDOWN = """# Policy Wording

## 5. Exclusions

DUMMY: The first paragraph, with **bold** words.

### 5.3 Suicide

DUMMY: Clause text.

- item one
- item two

| Year | Refund |
|------|--------|
| 1    | 80%    |
"""

FRONT = """---
breadcrumb: ["Test Product (999N001V02)", "Policy Wording v9"]
citation_prefix: Test_999N001V02_PolicyWording
doc_type: policy_wording
product_uin: 999N001V02
product_types: [term]
---
"""

MANIFEST = """snapshots:
  product: {snapshot_id: product-test-embed-down, approved_by: DUMMY-test}
documents:
  - {doc_id: "t:pw", collection: product, path: product/pw.md, version: v9,
     effective_from: 2026-09-01, effective_to: null, status: approved, by: DUMMY-test,
     at: 2026-09-02}
"""


def blocks(markdown: str) -> list[Block]:
    converter = DocumentConverter(allowed_formats=[InputFormat.MD])
    stream = DocumentStream(name="t.md", stream=BytesIO(markdown.encode()))
    return assets.to_blocks(converter.convert(stream).document)


def test_docling_markdown_becomes_headings_and_paragraphs() -> None:
    got = blocks(MARKDOWN)

    assert got[:5] == [
        Block(1, "Policy Wording"),
        Block(2, "5. Exclusions"),
        Block(None, "DUMMY: The first paragraph, with bold words."),
        Block(3, "5.3 Suicide"),
        Block(None, "DUMMY: Clause text."),
    ]
    assert got[5] == Block(None, "- item one\n- item two")
    assert got[6].level is None
    assert got[6].text.startswith("|") and "Year" in got[6].text and "80%" in got[6].text
    assert len(got) == 7


def kb(tmp_path: Path) -> assets.Kb:
    (tmp_path / "product").mkdir()
    (tmp_path / "product" / "pw.md").write_text(FRONT + MARKDOWN)
    (tmp_path / "review-manifest.yaml").write_text(MANIFEST)
    return assets.Kb(kb_dir=str(tmp_path), uri_base="test", collection_prefix="test_never_")


def test_a_parse_failure_names_the_document(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*args: object, **kwargs: object) -> None:
        raise RuntimeError("parser crashed")

    monkeypatch.setattr(DocumentConverter, "convert", broken)
    sources = assets.source_docs(kb(tmp_path))

    with pytest.raises(Failure, match=r"Docling could not parse t:pw \(product/pw.md\)"):
        assets.parsed(sources)


def test_an_unavailable_embed_route_fails_before_indexing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SS_TEI_EMBED_URL", "http://127.0.0.1:9")  # nothing listens there

    result = materialize(assets.ASSETS, resources={"kb": kb(tmp_path)}, raise_on_error=False)

    done = {e.asset_key.path[-1] for e in result.get_asset_materialization_events()}
    assert not result.success
    assert "approved" in done
    assert {"vectors", "indexed_snapshot"}.isdisjoint(done)


@pytest.mark.usefixtures("restore_logging")
def test_the_chunk_export_is_read_back_and_never_shown_or_overwritten(
    tmp_path: Path,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    fixture = kb(tmp_path)
    monkeypatch.setattr(cli.assets, "Kb", lambda: fixture)
    out = tmp_path_factory.mktemp("session") / "chunks.json"
    argv = ["chunks", "--collection", "product", "--out"]

    assert cli.main([*argv, str(out)]) == 0
    shown = capfd.readouterr()
    raw = json.loads(out.read_text(encoding="utf-8"))
    corpus = load_corpus(raw, "product", fixture.manifest())
    assert corpus.documents == {"t:pw"} and len(corpus.chunks) == len(raw["chunks"]) >= 1
    assert "80%" in "".join(c.text for c in corpus.chunks.values())  # the table, as chunked
    assert f"{len(corpus.chunks)} chunks from 1 documents" in shown.out
    everything = shown.out + shown.err + caplog.text
    assert "DUMMY: " not in everything and "Exclusions" not in everything
    assert not [c for c in corpus.chunks if c in everything]

    before = out.read_bytes()
    refused = [
        [*argv, str(out)],  # it exists
        [*argv, "chunks.json"],  # relative
        [*argv, str(assets.REPO / "chunks.json")],  # inside the repository
        ["chunks", "--collection", "product"],  # one option without the other
        ["chunks", "--out", str(out.with_name("other.json"))],
        ["verify", "--collection", "product", "--out", str(out.with_name("other.json"))],
    ]
    for call in refused:
        with pytest.raises(SystemExit) as stopped:
            cli.main(call)
        assert stopped.value.code == 2
    assert out.read_bytes() == before and not out.with_name("other.json").exists()
    assert not (assets.REPO / "chunks.json").exists()
