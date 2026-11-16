from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))


def test_memory_extracts_only_explicit_user_facts(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTSYS_DATA_ROOT", str(tmp_path))
    from store import Store
    import memory
    s = Store()
    c = s.create_conversation()
    m = s.add_message(c["id"], "user", "I prefer dark mode. My api_key=SECRET must stay private.")
    result = memory.update(s, c["id"], m["id"], m["content"])
    assert result["candidates"] and result["candidates"][0]["sensitive"]
    assert memory.get_context(s, c["id"])["summary"].startswith("User context:")
    s.close()


def test_file_preview_and_atomic_write(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTSYS_TOOL_ROOTS", str(tmp_path))
    import file_actions
    target = tmp_path / "note.txt"
    target.write_text("old\n", encoding="utf-8")
    preview = file_actions.unified_diff(str(target), "new\n")
    assert preview["changed"] and "-old" in preview["diff"] and "+new" in preview["diff"]
    file_actions.atomic_replace(str(target), "new\n")
    assert target.read_text(encoding="utf-8") == "new\n"
    assert (tmp_path / "note.txt.agentsys-backup").read_text(encoding="utf-8") == "old\n"
