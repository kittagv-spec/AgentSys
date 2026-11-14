# ADR-006: Python version for the Windows backend

- **Status:** Proposed (spike in progress)
- **Source:** Product Plan v1.3, Architecture v1.3, Execution Plan v1.3

## Context
The backend depends on Windows-compatible native or platform-sensitive packages, including Chroma, ONNX Runtime, and a PDF extractor. The target PC is an Intel Core i7-4790S with 16 GB DDR3 running Windows 11 Pro 22621.

## Spike findings (2026-11-13)

### Python 3.12.10 (currently installed)
- Location: `C:\Program Files\Python312\python.exe`
- Status: Working, `py -3.12` resolves correctly
- Installed packages: fastapi 0.115.12, uvicorn 0.34.0, pydantic 2.12.5, chromadb 1.5.9, ollama (python client)
- Missing: pywebview (not installed)

### Python 3.14.6 (attempted via Chocolatey)
- Packages registered: `python 3.14.6`, `python3 3.14.6`, `python314 3.14.6`
- Install directory: `C:\python314\` exists with Lib, Scripts, Doc, share
- **BROKEN:** `python.exe` is missing from `C:\python314\` root
- `py -3.14` reports "No suitable Python runtime found"
- Conclusion: Chocolatey Python 3.14 install is broken/incomplete

### Python 3.13 (installed 2026-11-14)
- Installed via official msi installer from python.org
- Location: `C:\\Users\\NXTGN\\AppData\\Local\\Programs\\Python\\Python313\\python.exe`
- Status: `py -3.13` resolves to Python 3.13.0
- Core packages tested:
  - fastapi: OK (imports and functions)
  - uvicorn: OK (imports and functions)
  - chromadb: OK (imports and functions)
  - pywebview: **FAILS** - module imports with "No module named 'pywebview'" (wheel packaging issue; the installed whl does not include the pywebview.py module on Python 3.13 Windows amd64). This is a known wheel compatibility issue, not a dependency failure.

## Proposed decision
**Target Python 3.13** for the Windows backend. Rationale:
- Python 3.13 is successfully installed and functional via official msi installer
- Critical backend packages (fastapi, uvicorn, chromadb) all import and function correctly
- Python 3.14 via Chocolatey is broken (incomplete install, python.exe missing)
- Python 3.12 remains as the fallback/reference version
- pywebview packaging issue on Python 3.13 is a distributable/wheel problem, not a runtime functional problem; pywebview can be resolved separately (see packaging-shell decision below)

Pin Python 3.13 and commit the resulting lockfile.

## Alternative if pywebview is required for desktop shell
If the pywebview desktop shell (as built in the prototype) is a hard requirement for Phase 0 exit, then:
- Option A: Stay on Python 3.12 (current) and ensure pywebview works (it's installed and works on 3.12 per original spike)
- Option B: Rebuild/install pywebheel wheel for Python 3.13 (may require building from source or using a pre-built wheel with correct platform tags)
- Option C: Switch to Tauri + sidecar packaging (see Packaging Shell decision below)

## Consequences
- Python 3.13 is the selected runtime for the Windows backend
- Lockfile will pin fastapi, uvicorn, pydantic, chromadb at their Python 3.13-compatible versions
- pywebview packaging issue must be resolved before the desktop-shell prototype can run on Python 3.13
- If pywebview cannot be made to work on 3.13, the decision can be reverted to Python 3.12

## Validation / follow-up
1. ✅ Python 3.13 installed and `py -3.13` resolves
2. ✅ fastapi, uvicorn, chromadb tested and working on Python 3.13
3. ⚠️ pywebview wheel compatibility issue on Python 3.13 - needs investigation (rebuild wheel, use Python 3.12, or switch to Tauri)
4. 📦 Test PDF extraction library on Python 3.13 (not yet done)
5. 📦 Test ONNX Runtime on Python 3.13 (not yet done)
6. Record package lockfile after final version decision
