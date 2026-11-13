#!/usr/bin/env python3
"""Phase 0 embedding benchmark for Ollama's /api/embeddings endpoint.

The script consumes a human-labeled JSONL retrieval set. It does not create or
modify models and does not send document text anywhere except the configured
local Ollama endpoint. Results contain model tags, measurements, and aggregate
metrics; source text is not copied into the output.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import statistics
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def system_memory_gb() -> tuple[float, float] | None:
    """Return (total physical GB, available physical GB) on Windows."""
    if os.name != "nt":
        return None
    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    scale = 1024 ** 3
    return status.ullTotalPhys / scale, status.ullAvailPhys / scale


class MemorySampler:
    """Sample system-wide available RAM; this is not model-attributed memory."""
    def __init__(self, interval_s: float = 0.25) -> None:
        self.interval_s = interval_s
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.samples: list[tuple[float, float]] = []

    def _sample(self) -> None:
        while not self.stop_event.is_set():
            sample = system_memory_gb()
            if sample is not None:
                self.samples.append(sample)
            self.stop_event.wait(self.interval_s)

    def start(self) -> None:
        self._sample()
        self.thread = threading.Thread(target=self._sample, daemon=True)
        self.thread.start()

    def stop(self) -> dict[str, float | str | None]:
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=2)
        if not self.samples:
            return {"measurement": "unavailable"}
        total_gb = statistics.median(sample[0] for sample in self.samples)
        available = [sample[1] for sample in self.samples]
        baseline_available = available[0]
        min_available = min(available)
        return {
            "measurement": "system-wide sampled RAM; includes OS and other processes",
            "total_physical_gb": round(total_gb, 3),
            "available_before_or_at_start_gb": round(baseline_available, 3),
            "minimum_available_during_benchmark_gb": round(min_available, 3),
            "system_available_ram_drop_gb": round(max(0.0, baseline_available - min_available), 3),
            "samples": len(self.samples),
        }


def load_dataset(path: Path) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    documents: list[dict[str, str]] = []
    queries: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_no, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_no}: {exc}") from exc
            kind = row.get("type")
            record_id = row.get("id")
            text = row.get("text")
            if kind not in {"document", "query"}:
                raise ValueError(f"Line {line_no}: type must be 'document' or 'query'.")
            if not isinstance(record_id, str) or not record_id.strip() or record_id in seen_ids:
                raise ValueError(f"Line {line_no}: id must be a unique, non-empty string.")
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Line {line_no}: text must be a non-empty string.")
            seen_ids.add(record_id)
            if kind == "document":
                documents.append({"id": record_id, "text": text})
            else:
                relevant = row.get("relevant_document_ids")
                if not isinstance(relevant, list):
                    raise ValueError(f"Line {line_no}: relevant_document_ids must be a list; use [] for unanswerable queries.")
                if any(not isinstance(item, str) for item in relevant):
                    raise ValueError(f"Line {line_no}: relevant_document_ids must contain strings.")
                queries.append({"id": record_id, "text": text, "relevant_document_ids": relevant})
    if not documents or not queries:
        raise ValueError("Dataset must contain at least one document and one query.")
    document_ids = {doc["id"] for doc in documents}
    for query in queries:
        missing = set(query["relevant_document_ids"]) - document_ids
        if missing:
            raise ValueError(f"Query {query['id']} references unknown documents: {sorted(missing)}")
    return documents, queries


def request_embedding(base_url: str, model: str, text: str, timeout_s: float) -> list[float]:
    url = base_url.rstrip("/") + "/api/embeddings"
    body = json.dumps({"model": model, "prompt": text}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Ollama HTTP {exc.code} for model {model}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cannot reach Ollama at {url}: {exc.reason}") from exc
    vector = payload.get("embedding")
    if not isinstance(vector, list) or not vector:
        raise RuntimeError(f"Ollama returned no embedding for model {model}.")
    if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in vector):
        raise RuntimeError(f"Ollama returned a non-numeric or non-finite vector for model {model}.")
    return [float(value) for value in vector]


def get_runtime_metadata(base_url: str, model: str, timeout_s: float) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "ollama_version": None,
        "model_digest": None,
        "quantization": None,
        "metadata_error": None,
    }
    try:
        version_request = urllib.request.Request(base_url.rstrip("/") + "/api/version")
        with urllib.request.urlopen(version_request, timeout=timeout_s) as response:
            metadata["ollama_version"] = json.loads(response.read().decode("utf-8")).get("version")
        tags_request = urllib.request.Request(base_url.rstrip("/") + "/api/tags")
        with urllib.request.urlopen(tags_request, timeout=timeout_s) as response:
            models = json.loads(response.read().decode("utf-8")).get("models", [])
        match = next((item for item in models if item.get("name") == model), None)
        if match is None:
            metadata["metadata_error"] = f"Model tag {model!r} was not found in /api/tags."
        else:
            metadata["model_digest"] = match.get("digest")
            metadata["quantization"] = match.get("details", {}).get("quantization_level")
    except Exception as exc:
        metadata["metadata_error"] = str(exc)
    return metadata


def cosine(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Embedding dimensions differ; refusing to compare vectors.")
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def recall_at_k(doc_vectors: dict[str, list[float]], query_vectors: dict[str, list[float]],
                queries: list[dict[str, Any]], k: int) -> float | None:
    values: list[float] = []
    for query in queries:
        vector = query_vectors[query["id"]]
        ranked = sorted(
            doc_vectors,
            key=lambda doc_id: cosine(vector, doc_vectors[doc_id]),
            reverse=True,
        )[:k]
        relevant = set(query["relevant_document_ids"])
        if relevant:
            values.append(len(relevant.intersection(ranked)) / len(relevant))
    return sum(values) / len(values) if values else None


def benchmark_model(model: str, documents: list[dict[str, str]], queries: list[dict[str, Any]],
                    base_url: str, timeout_s: float) -> dict[str, Any]:
    runtime_metadata = get_runtime_metadata(base_url, model, timeout_s)
    sampler = MemorySampler()
    sampler.start()
    started = time.perf_counter()
    first_call_s: float | None = None
    doc_vectors: dict[str, list[float]] = {}
    query_vectors: dict[str, list[float]] = {}
    dimension: int | None = None
    try:
        index_started = time.perf_counter()
        for document in documents:
            call_started = time.perf_counter()
            vector = request_embedding(base_url, model, document["text"], timeout_s)
            call_elapsed = time.perf_counter() - call_started
            if first_call_s is None:
                first_call_s = call_elapsed
            if dimension is None:
                dimension = len(vector)
            elif len(vector) != dimension:
                raise RuntimeError(f"Model {model} returned inconsistent vector dimensions.")
            doc_vectors[document["id"]] = vector
        index_elapsed = time.perf_counter() - index_started

        query_started = time.perf_counter()
        for query in queries:
            call_started = time.perf_counter()
            vector = request_embedding(base_url, model, query["text"], timeout_s)
            call_elapsed = time.perf_counter() - call_started
            if first_call_s is None:
                first_call_s = call_elapsed
            if len(vector) != dimension:
                raise RuntimeError(f"Model {model} returned inconsistent query/document dimensions.")
            query_vectors[query["id"]] = vector
        query_elapsed = time.perf_counter() - query_started
        total_elapsed = time.perf_counter() - started
        memory = sampler.stop()
        answerable_count = sum(bool(query["relevant_document_ids"]) for query in queries)
        unanswerable_count = len(queries) - answerable_count
        recall5 = recall_at_k(doc_vectors, query_vectors, queries, 5)
        recall10 = recall_at_k(doc_vectors, query_vectors, queries, 10)
        return {
            "model": model,
            "base_url": base_url,
            **runtime_metadata,
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "document_count": len(documents),
            "query_count": len(queries),
            "answerable_query_count": answerable_count,
            "unanswerable_query_count": unanswerable_count,
            "embedding_dimension": dimension,
            "first_embedding_call_s": round(first_call_s or 0.0, 4),
            "document_indexing_s": round(index_elapsed, 4),
            "documents_per_s": round(len(documents) / index_elapsed, 4) if index_elapsed else None,
            "query_embedding_s": round(query_elapsed, 4),
            "queries_per_s": round(len(queries) / query_elapsed, 4) if query_elapsed else None,
            "total_embedding_s": round(total_elapsed, 4),
            "recall_at_5": round(recall5, 4) if recall5 is not None else None,
            "recall_at_10": round(recall10, 4) if recall10 is not None else None,
            "ram": memory,
            "source_text_written_to_results": False,
        }
    except Exception:
        sampler.stop()
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path, help="Human-labeled JSONL retrieval dataset.")
    parser.add_argument("--models", required=True, nargs="+", help="Ollama embedding model tags to compare.")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434", help="Ollama base URL.")
    parser.add_argument("--timeout", type=float, default=180.0, help="Per-embedding request timeout in seconds.")
    parser.add_argument("--output", required=True, type=Path, help="Append raw per-model result records to this JSONL file.")
    args = parser.parse_args()

    try:
        documents, queries = load_dataset(args.dataset)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    failures = 0
    with args.output.open("a", encoding="utf-8") as output:
        for model in args.models:
            print(f"Benchmarking {model} with {len(documents)} documents and {len(queries)} queries...", flush=True)
            try:
                result = benchmark_model(model, documents, queries, args.base_url, args.timeout)
            except Exception as exc:
                failures += 1
                result = {
                    "model": model,
                    "base_url": args.base_url,
                    "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "error": str(exc),
                }
            output.write(json.dumps(result, ensure_ascii=False) + "\n")
            output.flush()
            print(json.dumps(result, ensure_ascii=False), flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
