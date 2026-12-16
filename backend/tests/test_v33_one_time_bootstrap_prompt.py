"""Regression tests for one-time per-session prompt bootstrap (DM & Group)."""

from types import SimpleNamespace

from app.core.config import settings
from app.services.muse_direct_runtime import prompting


def _agent(**overrides):
    data = {
        "id": 1,
        "handle": "alice",
        "display_name": "Alice",
        "role": "worker",
        "system_prompt": "你是一名精简高效的助手，只回答重点。",
        "transport": "muse_direct",
        "persona_synced_at": None,
        "muse_session_id": "sess-1",
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def _trigger(content="你好", msg_id=10, channel_id=5):
    return SimpleNamespace(
        id=msg_id,
        content=content,
        sender_name="主人",
        channel_id=channel_id,
        thread_id=None,
    )


def test_dm_prompt_sends_rules_once_then_only_user_message():
    agent = _agent()
    context = {
        "channel_id": 5,
        "channel_name": "私聊",
        "channel_type": "dm",
        "personal_memory": [{"content": "主人喜欢简洁回答"}],
        "tier1": [],
        "tier2": [],
        "tier3": [],
    }
    first = prompting._build_prompt(agent, SimpleNamespace(id=None), _trigger("第一句"), context, bootstrapped=False)
    assert "团队协作与系统守则" in first
    assert "你的专属职责" in first
    assert "主人长期记忆" in first
    assert "第一句" in first

    second = prompting._build_prompt(agent, SimpleNamespace(id=None), _trigger("第二句"), context, bootstrapped=True)
    assert second == "第二句"
    assert "团队协作与系统守则" not in second
    assert "你的专属职责" not in second
    assert "主人长期记忆" not in second


def test_group_prompt_bootstrapped_strips_repeated_rules_and_pull_template(monkeypatch):
    monkeypatch.setattr(settings, "context_pull_enabled", True)
    agent = _agent()
    context = {
        "channel_id": 7,
        "channel_name": "研发群",
        "channel_type": "group",
        "personal_memory": [{"content": "主人长期偏好"}],
        "tier1": [],
        "tier2": [],
        "tier3": [],
    }
    first = prompting._build_prompt(agent, SimpleNamespace(id=None), _trigger("开会", channel_id=7), context, bootstrapped=False)
    assert "你的专属职责" in first
    assert "按需上下文" in first
    assert "主人长期记忆" in first

    second = prompting._build_prompt(agent, SimpleNamespace(id=None), _trigger("继续", channel_id=7), context, bootstrapped=True)
    assert second == "[研发群·7] 主人：继续"
    assert "团队协作与系统守则" not in second
    assert "你的专属职责" not in second
    assert "按需上下文" not in second
    assert "主人长期记忆" not in second


def test_bootstrap_key_changes_only_when_session_or_persona_or_memory_changes():
    agent = _agent()
    ctx1 = {"personal_memory": [{"content": "规则A"}]}
    ctx2 = {"personal_memory": [{"content": "规则B"}]}
    k1 = prompting._prompt_bootstrap_key(agent, "sess-1", ctx1)
    k1_same = prompting._prompt_bootstrap_key(agent, "sess-1", ctx1)
    k_new_sess = prompting._prompt_bootstrap_key(agent, "sess-2", ctx1)
    k_new_mem = prompting._prompt_bootstrap_key(agent, "sess-1", ctx2)
    agent2 = _agent(system_prompt="新的职责")
    k_new_persona = prompting._prompt_bootstrap_key(agent2, "sess-1", ctx1)

    assert k1 == k1_same
    assert k1 != k_new_sess
    assert k1 != k_new_mem
    assert k1 != k_new_persona


def test_hubctl_offline_memory_and_seen_fallback(tmp_path):
    import json, subprocess, sys
    from app.services import hubctl_service

    hub_dir = tmp_path / ".hub"
    cache_dir = hub_dir / "cache"
    cache_dir.mkdir(parents=True)
    (hub_dir / "hubctl.py").write_text(hubctl_service.render_hubctl_script(), encoding="utf-8")
    (hub_dir / "config.json").write_text(
        json.dumps({"hub_url": "http://192.168.0.80:8910", "token": "t", "timeout": 15, "public_hub": False}),
        encoding="utf-8",
    )
    (cache_dir / "memory_7.json").write_text(
        json.dumps({"channel_id": 7, "summary": None, "items": [{"kind": "decision", "content": "ok"}], "cursor": 27, "unread_count": 0}),
        encoding="utf-8",
    )

    r_mem = subprocess.run([sys.executable, str(hub_dir / "hubctl.py"), "memory", "7"], capture_output=True, text=True, timeout=5)
    assert r_mem.returncode == 0, r_mem.stderr
    assert json.loads(r_mem.stdout)["cursor"] == 27

    r_seen = subprocess.run([sys.executable, str(hub_dir / "hubctl.py"), "seen", "7", "--to", "27"], capture_output=True, text=True, timeout=5)
    assert r_seen.returncode == 0, r_seen.stderr
    assert json.loads(r_seen.stdout)["offline"] is True


def test_hubctl_missing_memory_cache_returns_empty_and_unread_respects_cursor(tmp_path):
    import json, subprocess, sys
    from app.services import hubctl_service

    hub_dir = tmp_path / ".hub"
    cache_dir = hub_dir / "cache"
    cache_dir.mkdir(parents=True)
    (hub_dir / "hubctl.py").write_text(hubctl_service.render_hubctl_script(), encoding="utf-8")
    (hub_dir / "config.json").write_text(
        json.dumps({"hub_url": "http://192.168.0.80:8910", "token": "t", "timeout": 15, "public_hub": False}),
        encoding="utf-8",
    )
    (cache_dir / "channel_7.json").write_text(
        json.dumps({
            "channel_id": 7,
            "cursor": 33,
            "messages": [
                {"id": 32, "sender_role": "owner", "content": "旧消息"},
                {"id": 33, "sender_role": "self", "content": "已回复"},
            ],
        }),
        encoding="utf-8",
    )

    r_mem = subprocess.run([sys.executable, str(hub_dir / "hubctl.py"), "memory", "99"], capture_output=True, text=True, timeout=5)
    assert r_mem.returncode == 0, r_mem.stderr
    mem_data = json.loads(r_mem.stdout)
    assert mem_data["items"] == [] and mem_data["cursor"] == 0

    r_unr = subprocess.run([sys.executable, str(hub_dir / "hubctl.py"), "unread", "7"], capture_output=True, text=True, timeout=5)
    assert r_unr.returncode == 0, r_unr.stderr
    assert json.loads(r_unr.stdout)["messages"] == []


def test_group_prompt_bootstrapped_adds_one_line_unread_hint_only_when_peers_spoke(monkeypatch):
    monkeypatch.setattr(settings, "context_pull_enabled", True)
    agent = _agent()
    ctx_with_unread = {
        "channel_id": 7,
        "channel_name": "研发群",
        "channel_type": "group",
        "tier1": [],
        "tier2": [],
        "tier3": [
            {"id": 1, "sender_type": "agent", "sender_id": 1, "sender_name": "Alice", "msg_type": "text", "content": "旧发言"},
            {"id": 2, "sender_type": "agent", "sender_id": 2, "sender_name": "Bob", "msg_type": "text", "content": "方案已改"},
            {"id": 3, "sender_type": "human", "sender_id": 0, "sender_name": "主人", "msg_type": "text", "content": "你怎么看"},
        ],
    }
    prompt = prompting._build_prompt(
        agent, SimpleNamespace(id=None), _trigger("你怎么看", msg_id=3, channel_id=7), ctx_with_unread, bootstrapped=True
    )
    assert prompt.startswith("[研发群·7] 主人：你怎么看")
    assert "期间有 1 条队友未读" in prompt
    assert "hubctl.py unread 7" in prompt
    assert "团队协作与系统守则" not in prompt
    assert "你的专属职责" not in prompt
