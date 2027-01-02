# test_tts.py — /tts: 글 다듬기 · 목소리 프로세스 · 테스트 서버에만 보이기 · 가입 전에도 쓸 수 있음
import asyncio
import sys

import pytest

import release
import services.tts as T


def test_clean():
    assert T.clean("<@123> 안녕 <@!456>", {123: "규완"}) == "규완 안녕 누군가"
    assert T.clean("이거 봐 https://example.com/a?b=1 <:kiko:999> <#1> <@&2>") == "이거 봐 링크 kiko"
    assert T.clean("ㅋㅋㅋㅋㅋㅋㅋㅋㅋㅋ") == "ㅋㅋㅋㅋㅋ"
    assert T.clean("  여러   줄\n\n글  ") == "여러 줄 글"
    assert len(T.clean("가나다" * 200)) == T.MAX_LEN
    assert T.clean("https://x.y") == "링크" and T.clean("<#5>") == ""


FAKE = """import json, sys
print(json.dumps({"ok": %s, "error": "no memory"}), flush=True)
for line in sys.stdin:
    r = json.loads(line)
    if r["text"] == "죽어":
        sys.exit(1)
    if r["text"] == "!!":
        print(json.dumps({"ok": False, "error": "x"}), flush=True)
        continue
    open(r["path"], "a").write(r["voice"] + r["text"])
    print(json.dumps({"ok": True}), flush=True)
"""


def _fake(monkeypatch, tmp_path, ok="True"):
    f = tmp_path / "fake.py"
    f.write_text(FAKE % ok)
    monkeypatch.setattr(T, "ENGINE", None)
    monkeypatch.setattr(T.Engine, "_command", lambda self: [sys.executable, str(f)])


def test_synthesize(monkeypatch, tmp_path):
    """한 프로세스를 계속 쓰고, 문장 하나가 실패해도 이어 쓰고, 프로세스가 죽으면 다시 켠다."""
    _fake(monkeypatch, tmp_path)

    async def go():
        out = tmp_path / "a.wav"
        await T.synthesize("안녕", "남자 2", str(out))
        pid = T.ENGINE.proc.pid
        with pytest.raises(RuntimeError):
            await T.synthesize("!!", "여자 1", str(out))
        await T.synthesize("또", "없는 목소리", str(out))
        assert T.ENGINE.proc.pid == pid and out.read_text() == "M2안녕F1또"
        with pytest.raises(RuntimeError):
            await T.synthesize("죽어", "여자 1", str(out))
        await T.synthesize("다시", "여자 1", str(out))
        assert out.read_text().endswith("F1다시")
        proc = T.ENGINE.proc
        T.ENGINE._idle()   # 오래 안 쓰면 끈다
        await proc.wait()
        assert T.ENGINE.proc is None
    asyncio.run(go())


def test_cannot_start(monkeypatch, tmp_path):
    out = str(tmp_path / "a.wav")
    _fake(monkeypatch, tmp_path, "False")
    with pytest.raises(RuntimeError, match="no memory"):
        asyncio.run(T.synthesize("안녕", "여자 1", out))
    monkeypatch.undo()
    monkeypatch.setattr(T, "ENGINE", None)
    monkeypatch.setattr(T, "HOME", tmp_path / "none")   # 설치 전
    with pytest.raises(RuntimeError):
        asyncio.run(T.synthesize("안녕", "여자 1", out))


def test_test_guild_only():
    assert "tts" not in release.hidden_commands(release.TEST_GUILD)
    assert "tts" in release.hidden_commands(1408836309971243251)
    assert release.TTS_GUILDS == {release.TEST_GUILD}


def test_gate_free():
    src = open("bot.py", encoding="utf-8").read()
    assert src.count('"cogs.tts"') == 2   # 켤 때 · 리로드 둘 다
    assert '"명령어", "tts"}' in src


def test_cog_loads():
    import cogs.tts as C
    cmd = C.TTS.tts
    assert cmd.name == "tts" and [p.name for p in cmd.parameters] == ["문장", "목소리"]
