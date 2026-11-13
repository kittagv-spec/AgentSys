# Phase 0 embedding benchmark

The harness is `scripts/benchmark_embeddings.py`. It calls the local Ollama `/api/embeddings` endpoint, embeds all labeled documents and queries, computes mean Recall@5 and Recall@10, reports document/query throughput, and samples system-wide available RAM during each model run. It uses only the Python standard library and writes no source text into benchmark results.

## Dataset format

Use UTF-8 JSONL with one record per line. IDs must be unique across document and query records. Answerable queries list one or more known relevant document IDs; unanswerable queries use an empty `relevant_document_ids` list. Build and review these labels from representative documents before using results to select a model; do not treat a schema example as evaluation data.

```jsonl
{"type":"document","id":"doc-001","text":"<representative source passage>"}
{"type":"query","id":"query-001","text":"<question answerable from the passage>","relevant_document_ids":["doc-001"]}
```

Use enough representative passages and questions to cover the intended document mix. The full AgentSys retrieval plan calls for 60 questions, including at least 15 unanswerable questions. Unanswerable questions should have an empty relevant set, so the current harness (which computes Recall@k only for answerable questions) should not be used to evaluate abstention; handle abstention in the separate grounded-answer evaluation.

The current provisional set is `samples/phase0_embedding_golden.jsonl`: 15 curated passages from the AgentSys v1.3 planning documents and 60 questions (45 answerable, 15 unanswerable). It is structurally validated, but it is a plan-document smoke-test corpus, not a representative acceptance set. It contains no representative personal files, email, OCR scans, or actual spreadsheets; its spreadsheet-category questions only test facts in the spreadsheet-ingestion requirements passage, not spreadsheet extraction. Expand and review the set with representative target documents before using it to choose a production embedding model or claim retrieval quality.

## Run

The three candidates for the initial comparison are the installed `nomic-embed-text:latest` baseline, BGE-small, and one other small model, matching the Phase 0 plan. The Ollama Registry lists `qllama/bge-small-en-v1.5:latest` at 37 MB with a 512-token context ([model page](https://ollama.com/qllama/bge-small-en-v1.5)). The official Ollama Library lists `all-minilm:latest` at 46 MB with a 512-token context ([model page](https://ollama.com/library/all-minilm)); it is the additional small candidate. The installed Nomic tag is listed at 274 MB with a 2K context ([model page](https://ollama.com/library/nomic-embed-text)). Registry sizes and contexts are reference metadata; benchmark actual performance on the target PC.

From the repository root, after the Ollama server is running in the user's interactive Windows session, download the two small candidates and verify all exact tags:

```powershell
ollama pull qllama/bge-small-en-v1.5:latest
ollama pull all-minilm:latest
ollama list
```

Then run the comparison in that same user context. Keep `ollama serve` running in its existing window:

```powershell
python .\scripts\benchmark_embeddings.py `
  --dataset .\samples\phase0_embedding_golden.jsonl `
  --models nomic-embed-text:latest qllama/bge-small-en-v1.5:latest all-minilm:latest `
  --base-url http://127.0.0.1:11434 `
  --output .\.work\embedding-benchmark-results.jsonl
```

The script appends one JSON result record per model. Preserve the exact model tags and Ollama version alongside the results. Run models under the same conditions and avoid concurrent model inference. The first embedding-call time may include cold model loading if that model was not already resident.

## Interpretation and limitations

Recall@5/10 is the mean fraction of labeled relevant documents present in each query's top-k results, ranked by cosine similarity. The RAM field is **system-wide sampled available RAM**, not RAM attributable solely to the embedding model; other active processes can affect it. Record baseline idle RAM and process-level observations separately before using it as a model RAM estimate.

A comparison is not complete until the same curated dataset, hardware, Ollama version, model settings, and run procedure are used for each candidate. Candidate tags and their availability must be verified on the target installation. No benchmark has been executed yet: the current execution session's request to `127.0.0.1:11434` was denied by a Windows socket access-permission error.
