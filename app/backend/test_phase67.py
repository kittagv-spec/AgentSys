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
    assert result["candidates"] and any(item["sensitive"] for item in result["candidates"])
    assert "SECRET" not in memory.get_context(s, c["id"])["summary"]
    candidate_id = s._conn.execute("SELECT id FROM memory_candidates WHERE conversation_id=? AND sensitive=1", (c["id"],)).fetchone()[0]
    memory.review_candidate(s, c["id"], candidate_id, "approved")
    assert "redacted sensitive content" in memory.prompt_context(s, c["id"])
    s.close()


def test_memory_prompt_context_is_assembled(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTSYS_DATA_ROOT", str(tmp_path))
    import store as store_mod
    import main
    s = store_mod.Store()
    monkeypatch.setattr(main, "store", s)
    c = s.create_conversation()
    m = s.add_message(c["id"], "user", "I prefer concise answers.")
    import memory
    memory.update(s, c["id"], m["id"], m["content"])
    history = main._history(c["id"])
    assert history[0]["role"] == "system"
    assert "I prefer concise answers" in history[0]["content"]
    s.close()



    monkeypatch.setenv("AGENTSYS_TOOL_ROOTS", str(tmp_path))
    import file_actions
    target = tmp_path / "note.txt"
    target.write_text("old\n", encoding="utf-8")
    preview = file_actions.unified_diff(str(target), "new\n")
    assert preview["changed"] and "-old" in preview["diff"] and "+new" in preview["diff"]
    file_actions.atomic_replace(str(target), "new\n")
    assert target.read_text(encoding="utf-8") == "new\n"
    assert (tmp_path / "note.txt.agentsys-backup").read_text(encoding="utf-8") == "old\n"
