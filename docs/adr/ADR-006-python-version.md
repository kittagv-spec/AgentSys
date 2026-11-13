# ADR-006: Python version for the Windows backend

- **Status:** Proposed
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
The backend depends on Windows-compatible native or platform-sensitive packages, including Chroma, ONNX Runtime, and a PDF extractor.

## Proposed decision
Target Python 3.14 only if the complete Windows dependency spike passes; otherwise use Python 3.13. Pin the selected version and commit the resulting lockfile.

## Consequences
The runtime cannot be finalized until package availability, install/build behavior, and the chosen PDF/OCR dependencies are tested on Windows.

## Validation / follow-up
Run the Phase 0 compatibility spike for Python 3.14 and 3.13, record exact package versions/results, then decide.
