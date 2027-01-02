# test_tts.py — /tts: 글 다듬기 · 구글 호출 · 월 한도 · 테스트 서버에만 보이기 · 가입 전에도 쓸 수 있음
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


@pytest.fixture
def google(monkeypatch, tmp_path):
    sent = []

    async def ok(text, key):
        sent.append((text, key))
        return b"ogg"
    monkeypatch.setattr(T, "USAGE_DB", tmp_path / "u.sqlite3")
    monkeypatch.setattr(T, "_request", ok)
    monkeypatch.setenv("GOOGLE_TTS_API_KEY", "k")
    return sent


def test_synthesize(google, tmp_path, monkeypatch):
    out = tmp_path / "a.ogg"
    asyncio.run(T.synthesize("안녕", str(out)))
    assert out.read_bytes() == b"ogg" and google == [("안녕", "k")]
    monkeypatch.delenv("GOOGLE_TTS_API_KEY")
    with pytest.raises(RuntimeError):
        asyncio.run(T.synthesize("안녕", str(out)))


def test_monthly_cap(google, tmp_path, monkeypatch):
    """무료 한도 전에 멈추고 (구글로 보내지 않는다), 달이 바뀌면 다시 된다."""
    monkeypatch.setattr(T, "MONTHLY_CAP", 5)
    monkeypatch.setattr(T, "_month", lambda: "2027-01")
    out = str(tmp_path / "a.ogg")
    asyncio.run(T.synthesize("가나다라마", out))
    with pytest.raises(T.LimitReached):
        asyncio.run(T.synthesize("바", out))
    assert len(google) == 1
    monkeypatch.setattr(T, "_month", lambda: "2027-02")
    asyncio.run(T.synthesize("바", out))
    assert len(google) == 2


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
