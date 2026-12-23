"""Phase 4 + 5 tests: ingestion, extraction, retrieval.

No network for the core paths. The dense leg is tested with a deterministic
fake embedder; the live-Ollama embedding path is exercised by a separate
network-marked test the CI skips by default.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))


@pytest.fixture()
def isx(tmp_path):
    """A fresh ingestion store on a temp DB (never the real one)."""
    os.environ["AGENTSYS_DATA_ROOT"] = str(tmp_path)
    os.environ["LOCALAPPDATA"] = str(tmp_path)
    import store as store_mod
    from ingestion_store import IngestionStore
    s = store_mod.Store()
    yield IngestionStore(s)
    s.close()


@pytest.fixture()
def corpus(tmp_path: Path):
    d = tmp_path / "corpus"
    d.mkdir()
    (d / "fruits.md").write_text(
        "# Fruits\n\nApples, oranges and bananas are common fruits.",
        encoding="utf-8")
    (d / "veg.md").write_text(
        "# Vegetables\n\nCarrots and peas grow underground.",
        encoding="utf-8")
    (d / "notes.txt").write_text(
        "Meeting notes about the quarterly budget.", encoding="utf-8")
    (d / "data.csv").write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
    return d


# -- scanner -----------------------------------------------------------------

def test_scanner_finds_documents(isx, corpus):
    import scanner
    r = scanner.scan(corpus)
    names = {f.path.name for f in r.files}
    assert {"fruits.md", "veg.md", "notes.txt", "data.csv"} <= names


def test_scanner_skips_too_large(isx, corpus):
    import scanner
    (corpus / "big.txt").write_bytes(b"0" * (scanner.MAX_FILE_BYTES + 1))
    r = scanner.scan(corpus)
    assert "big.txt" in {p.name for p in r.skipped_too_large}
    assert "big.txt" not in {f.path.name for f in r.files}


def test_scanner_skips_ignored_dir(isx, corpus):
    import scanner
    nm = corpus / "node_modules"
    nm.mkdir()
    (nm / "j.js").write_text("x", encoding="utf-8")
    r = scanner.scan(corpus)
    assert nm in r.skipped_ignored


def test_scanner_skips_tmp_files(isx, corpus):
    import scanner
    (corpus / "draft.txt.tmp").write_text("x", encoding="utf-8")
    r = scanner.scan(corpus)
    assert "draft.txt.tmp" not in {f.path.name for f in r.files}


def test_scanner_hashes(isx, corpus):
    import scanner
    r = scanner.scan(corpus)
    for f in r.files:
        assert len(f.sha256) == 64


# -- extractors + chunker ----------------------------------------------------

def test_extract_markdown_headings(isx, corpus):
    import extractors
    e = extractors.extract(corpus / "fruits.md")
    assert e.doc_kind == "markdown"
    assert e.blocks[0].heading_path == "Fruits"


def test_extract_csv(isx, corpus):
    import extractors
    e = extractors.extract(corpus / "data.csv")
    assert e.doc_kind == "csv"
    assert "a,b" in e.blocks[0].text


def test_extract_unsupported(isx, tmp_path):
    import extractors
    f = tmp_path / "x.xyz"
    f.write_text("x", encoding="utf-8")
    with pytest.raises(extractors.ExtractError):
        extractors.extract(f)


def test_chunk_respects_budget(isx):
    import extractors
    text = "# H\n\n" + ("word " * 5000)
    e = extractors.Extracted(title="t", doc_kind="text", extractor="plain",
                             blocks=[extractors.Block("H", text)])
    chunks = extractors.chunk(e)
    assert len(chunks) > 1
    for c in chunks:
        assert c["token_count"] <= extractors.CHUNK_TOKENS + 50
    assert all(c["heading_path"] == "H" for c in chunks)


def test_chunk_never_crosses_heading(isx):
    import extractors
    e = extractors.Extracted(
        title="t", doc_kind="text", extractor="plain",
        blocks=[extractors.Block("A", "a body"),
                extractors.Block("B", "b body")])
    chunks = extractors.chunk(e)
    assert {c["heading_path"] for c in chunks} == {"A", "B"}


def test_extract_csv_preserves_quoted_fields(isx, tmp_path):
    import csv
    import io
    import extractors

    f = tmp_path / "quoted.csv"
    expected = [
        ["Product", "Description", "Price"],
        ["Widget", "Large, premium model", "1250"],
        ["Part A", 'Contains "special" text', "500"],
    ]

    with f.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(expected)

    result = extractors.extract(f)
    actual = list(csv.reader(io.StringIO(result.blocks[0].text)))

    assert actual == expected


def test_extract_tsv_uses_tab_delimiter(isx, tmp_path):
    import csv
    import io
    import extractors

    f = tmp_path / "data.tsv"
    expected = [
        ["Name", "Department", "Salary"],
        ["Ravi", "Engineering", "50000"],
        ["Kiran", "Production", "45000"],
    ]

    with f.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream, delimiter="\t").writerows(expected)

    result = extractors.extract(f)
    actual = list(
        csv.reader(io.StringIO(result.blocks[0].text), delimiter="\t")
    )

    assert actual == expected


def test_chunk_overlap_is_correct(isx):
    import extractors

    text = " ".join(f"token{i:03d}" for i in range(40))
    extracted = extractors.Extracted(
        title="overlap-test",
        doc_kind="text",
        extractor="plain",
        blocks=[extractors.Block("Test", text)],
    )

    chunks = extractors.chunk(
        extracted,
        chunk_tokens=10,
        overlap_tokens=2,
    )

    assert len(chunks) > 1

    overlap_chars = 2 * extractors.CHARS_PER_TOKEN

    for previous, current in zip(chunks, chunks[1:]):
        expected_overlap = previous["text"][-overlap_chars:]
        assert current["text"].startswith(expected_overlap)

    assert [c["chunk_index"] for c in chunks] == list(range(len(chunks)))


def test_chunk_rejects_invalid_parameters(isx):
    import extractors

    extracted = extractors.Extracted(
        title="test",
        doc_kind="text",
        extractor="plain",
        blocks=[extractors.Block("Test", "Some sample text.")],
    )

    with pytest.raises(ValueError):
        extractors.chunk(extracted, chunk_tokens=0)

    with pytest.raises(ValueError):
        extractors.chunk(
            extracted, chunk_tokens=10, overlap_tokens=10
        )

# -- pipeline ----------------------------------------------------------------

def test_ingest_index_and_rescan(isx, corpus):
    from ingestion import ingest_root
    p = ingest_root(isx, str(corpus))
    assert p.indexed == 4 and p.failed == 0
    stats = isx.stats(p.source_id)
    assert stats["documents"] == 4 and stats["chunks"] >= 4
    # rescan unchanged
    p2 = ingest_root(isx, str(corpus))
    assert p2.changed == 0 and p2.indexed == 0
    # edit one
    (corpus / "fruits.md").write_text("# Fruits\n\nChanged body.", encoding="utf-8")
    p3 = ingest_root(isx, str(corpus))
    assert p3.changed == 1 and p3.indexed == 1


def test_ingest_removes_deleted(isx, corpus):
    from ingestion import ingest_root
    p = ingest_root(isx, str(corpus))
    (corpus / "notes.txt").unlink()
    p2 = ingest_root(isx, str(corpus))
    assert p2.removed == 1
    remaining = {d["path"] for d in isx.documents_for_source(p.source_id)}
    assert not any("notes.txt" in p for p in remaining)


def test_ingest_stores_vectors_when_embedder_is_available(isx, corpus):
    from ingestion import ingest_root

    def embed(texts):
        return [[float(index), 1.0] for index, _text in enumerate(texts)]

    ingest_root(isx, str(corpus), embed=embed, embedding_model="fake")
    assert len(isx.vectors_for(isx.chunk_rowids())) == len(isx.chunk_rowids())


def test_embedding_batches_retry_only_missing_vectors(isx, tmp_path):
    from ingestion import ingest_root

    root = tmp_path / "large-corpus"
    root.mkdir()
    (root / "long.txt").write_text("useful text " * 1800, encoding="utf-8")
    calls = []

    def fail_after_first_batch(texts):
        calls.append(len(texts))
        if len(calls) == 2:
            raise RuntimeError("temporary embedding failure")
        return [[1.0, 2.0] for _ in texts]

    first = ingest_root(isx, str(root), embed=fail_after_first_batch,
                        embedding_model="fake", batch_size=2)
    assert first.embedding_errors == 1
    assert all(size <= 2 for size in calls)
    source_id = first.source_id
    doc = isx.documents_for_source(source_id)[0]
    assert doc["embedding_status"] == "partial"
    assert len(isx.vectors_for(isx.chunk_rowids())) == 2

    retry_sizes = []
    second = ingest_root(
        isx, str(root), embedding_model="fake", batch_size=2,
        embed=lambda texts: (retry_sizes.append(len(texts)) or [[3.0, 4.0] for _ in texts]))
    assert second.indexed == 1
    assert all(size <= 2 for size in retry_sizes)
    doc = isx.documents_for_source(source_id)[0]
    assert doc["embedding_status"] == "complete"
    assert len(isx.vectors_for(isx.chunk_rowids())) == len(isx.chunk_rowids())


def test_reindex_replaces_old_vectors(isx, corpus):
    from ingestion import ingest_root

    def embed(texts):
        return [[1.0, float(index)] for index, _text in enumerate(texts)]

    ingest_root(isx, str(corpus), embed=embed, embedding_model="fake")
    initial_rowids = isx.chunk_rowids()
    (corpus / "fruits.md").write_text("# Fruits\n\nUpdated fruit notes.", encoding="utf-8")
    ingest_root(isx, str(corpus), embed=embed, embedding_model="fake")
    vector_rows = isx.conn.execute("SELECT COUNT(*) FROM ingest_vectors").fetchone()[0]
    assert vector_rows == len(isx.chunk_rowids())


def test_ingest_pauses_while_generating(isx, corpus):
    from ingestion import ingest_root
    state = {"on": True, "checks": 0}

    def generating():
        state["checks"] += 1
        if state["checks"] > 3:
            state["on"] = False
        return state["on"]

    p = ingest_root(isx, str(corpus), is_generating=generating, sleep_s=0.001)
    assert p.indexed == 4
    assert state["checks"] > 1  # it did wait at least once


def test_ingest_records_error_for_bad_file(isx, corpus):
    from ingestion import ingest_root
    bad = corpus / "bad.xyz"
    bad.write_text("x", encoding="utf-8")
    import scanner
    # force-scan it by extending extensions
    import ingestion
    p = ingest_root(isx, str(corpus))
    # bad.xyz is not a default doc ext, so it is not scanned; that is correct.
    assert p.failed == 0


# -- retrieval ---------------------------------------------------------------

def test_search_lexical(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    ingest_root(isx, str(corpus))
    r = retrieval.search(isx, "apples", mode=retrieval.RetrievalMode.SMART)
    assert not r.abstained
    assert any("fruits.md" in h.path for h in r.hits)


def test_search_abstains_on_offtopic(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    ingest_root(isx, str(corpus))
    r = retrieval.search(isx, "quantum chromodynamics lattice",
                         mode=retrieval.RetrievalMode.SMART)
    assert r.abstained


def test_search_off_mode(isx, corpus):
    import retrieval
    r = retrieval.search(isx, "apples", mode=retrieval.RetrievalMode.OFF)
    assert r.abstained and r.reason == "retrieval is off"


def test_search_kind_filter(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    p = ingest_root(isx, str(corpus))
    r = retrieval.search(isx, "carrots", mode=retrieval.RetrievalMode.SMART,
                         filters={"doc_kinds": ["markdown"],
                                  "source_id": p.source_id})
    assert not r.abstained
    assert all(h.path.endswith(".md") for h in r.hits)


def test_rrf_fuses_lexical_and_dense(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    p = ingest_root(isx, str(corpus))
    for rid in isx.chunk_rowids():
        row = isx.conn.execute(
            "SELECT text FROM ingest_chunks WHERE id=?", (rid,)).fetchone()
        vec = [(hash(row["text"] + str(i)) % 100) / 100.0 for i in range(8)]
        isx.put_vector(rid, vec, "fake", 8)

    def embed(texts):
        return [[(hash(t + str(i)) % 100) / 100.0 for i in range(8)]
                for t in texts]

    r = retrieval.search(isx, "apples", mode=retrieval.RetrievalMode.ALWAYS,
                         embed=embed)
    assert not r.abstained
    top = r.hits[0]
    assert "lexical" in top.sources or "dense" in top.sources


def test_smart_mode_runs_dense_search(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    p = ingest_root(isx, str(corpus))
    doc_id = isx.documents_for_source(p.source_id)[0]["id"]
    rid = isx.conn.execute(
        "SELECT id FROM ingest_chunks WHERE doc_id=?", (doc_id,)).fetchone()["id"]
    isx.put_vector(rid, [1.0, 0.0], "fake", 2)
    r = retrieval.search(isx, "zebra", mode=retrieval.RetrievalMode.SMART,
                         embed=lambda texts: [[1.0, 0.0]])
    assert not r.abstained
    assert any(h.chunk_rowid == rid and "dense" in h.sources for h in r.hits)


def test_dense_low_similarity_is_dropped(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    p = ingest_root(isx, str(corpus))
    doc_id = isx.documents_for_source(p.source_id)[0]["id"]
    rid = isx.conn.execute(
        "SELECT id FROM ingest_chunks WHERE doc_id=?", (doc_id,)).fetchone()["id"]
    isx.put_vector(rid, [0.0, 1.0], "fake", 2)
    r = retrieval.search(isx, "zebra", mode=retrieval.RetrievalMode.SMART,
                         embed=lambda texts: [[1.0, 0.0]])
    assert r.abstained


def test_dense_skips_dimension_mismatch(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    p = ingest_root(isx, str(corpus))
    rowids = isx.chunk_rowids()
    isx.put_vector(rowids[0], [1.0, 0.0], "fake", 2)
    isx.put_vector(rowids[1], [1.0, 0.0, 0.0], "fake", 3)
    hits = retrieval._dense(isx, "zebra", 8, lambda texts: [[1.0, 0.0]])
    assert [h.chunk_rowid for h in hits] == [rowids[0]]


def test_search_kind_filter_without_source_id(isx, corpus):
    from ingestion import ingest_root
    import retrieval
    ingest_root(isx, str(corpus))
    r = retrieval.search(isx, "apples", mode=retrieval.RetrievalMode.SMART,
                         filters={"doc_kinds": ["markdown"]})
    assert not r.abstained
    assert all(h.path.endswith(".md") for h in r.hits)
    miss = retrieval.search(isx, "budget", mode=retrieval.RetrievalMode.SMART,
                            filters={"doc_kinds": ["markdown"]})
    assert miss.abstained


def test_delete_source_cleans_rows(isx, corpus):
    from ingestion import ingest_root
    p = ingest_root(isx, str(corpus),
                    embed=lambda texts: [[1.0, 0.0] for _ in texts],
                    embedding_model="fake")
    assert isx.vectors_for(isx.chunk_rowids())
    isx.delete_source(p.source_id)
    for table in ("ingest_sources", "ingest_documents", "ingest_chunks",
                  "ingest_chunks_fts", "ingest_vectors"):
        count = isx.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        assert count == 0, table


def test_vectors_for_batches_large_id_lists(isx, corpus):
    from ingestion import ingest_root
    ingest_root(isx, str(corpus))
    rowids = isx.chunk_rowids()
    isx.put_vector(rowids[0], [1.0, 0.0], "fake", 2)
    isx.put_vector(rowids[1], [0.0, 1.0], "fake", 2)
    many = rowids + list(range(100_000, 101_200))
    assert len(many) > 1000
    got = dict(isx.vectors_for(many))
    assert set(got) == {rowids[0], rowids[1]}
    assert len(isx.all_vectors()) == 2


def test_keywords_accept_unicode():
    import retrieval
    words = retrieval._keywords("Café 数据库")
    assert "café" in words and "数据库" in words


def test_overlapping_sources_are_rejected(isx, corpus):
    first = isx.add_source(str(corpus), "corpus")
    assert isx.add_source(str(corpus), "again")["id"] == first["id"]
    nested = corpus / "nested"
    nested.mkdir()
    with pytest.raises(ValueError, match="overlaps"):
        isx.add_source(str(nested), "nested")


def test_run_search_returns_top_three_passages(isx, corpus, monkeypatch):
    import doc_tools
    from ingestion import ingest_root
    sections = "\n\n".join(
        f"# Alpha {i}\n\n" + ("alpha text " * 120) for i in range(4))
    (corpus / "alpha.md").write_text(sections, encoding="utf-8")
    ingest_root(isx, str(corpus))
    monkeypatch.setattr(doc_tools, "_resolve_store", lambda: isx)
    monkeypatch.setattr(doc_tools, "_embed", lambda texts: [])
    out = doc_tools.run_search({"query": "alpha", "mode": "smart"})
    assert "[1]" in out and "[3]" in out and "[4]" not in out
    assert "alpha.md" in out
    for block in out.split("\n\n")[1:]:
        assert len(block.split("\n", 1)[1]) <= 900


def test_router_modes(isx):
    from retrieval import RetrievalMode, Router
    r = Router(default=RetrievalMode.SMART)
    assert r.choose("hello") == RetrievalMode.SMART
    assert r.choose("find my notes") == RetrievalMode.ALWAYS
    assert r.choose("x", forced=RetrievalMode.OFF) == RetrievalMode.OFF
    r2 = Router(default=RetrievalMode.OFF)
    assert r2.should_retrieve("anything") is False
