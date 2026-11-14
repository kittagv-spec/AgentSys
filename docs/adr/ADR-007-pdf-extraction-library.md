# ADR-007: PDF extraction library and licensing

- **Status:** Proposed / Open (pypdf selected as Phase 0 candidate, 2026-11-14; final acceptance pending)
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
PDF text extraction is a high-priority V1 format. PyMuPDF is identified in the plans as having AGPL or commercial licensing implications for distribution.

## Update (2026-11-14)
- **pypdf 7.1.0** verified working on Python 3.13.0 (imports and basic extraction) during the ADR-006 spike; recorded as the Phase 0 candidate.
- Licensing: pypdf is MIT-licensed — no AGPL conflict for the intended local distribution model. A final licensing/distribution review and a representative-PDF quality comparison (page metadata, failure handling) remain open before this ADR is closed.

## Decision
Candidate selected: pypdf 7.1.0. Final acceptance pending the validation below.

## Consequences
The choice affects dependency compatibility, installer contents, extraction quality, and distribution obligations.

## Validation / follow-up
Compare suitable Windows-compatible extractors on representative PDFs, including page metadata and failure handling. Review licensing for the intended distribution model before selection.
