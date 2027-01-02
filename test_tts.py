# test_tts.py — /tts: 글 다듬기 · 엔진 고르기 · 테스트 서버에만 보이기 · 가입 전에도 쓸 수 있음
import asyncio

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


def test_no_engine_fails(monkeypatch):
    monkeypatch.setattr(T, "ENGINE", None)
    with pytest.raises(RuntimeError):
        asyncio.run(T.synthesize("안녕", "/tmp/x.audio"))


def test_engine_used(monkeypatch):
    seen = []

    async def ok(text, voice, path):
        seen.append((text, voice, path))
    monkeypatch.setattr(T, "ENGINES", {"가짜": ok})
    monkeypatch.setattr(T, "ENGINE", "가짜")
    assert asyncio.run(T.synthesize("안녕", "/tmp/x.audio")) == "가짜" and seen == [("안녕", None, "/tmp/x.audio")]

    async def bad(text, voice, path):
        raise OSError("blocked")
    monkeypatch.setattr(T, "ENGINES", {"가짜": bad})
    with pytest.raises(RuntimeError):
        asyncio.run(T.synthesize("안녕", "/tmp/x.audio"))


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
    assert cmd.name == "tts" and [p.name for p in cmd.parameters] == ["문장"]
