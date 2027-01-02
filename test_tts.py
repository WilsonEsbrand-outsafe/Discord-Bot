# test_tts.py — /tts: 글 다듬기 · 타입캐스트 호출 · 테스트 서버에만 보이기 · 가입 전에도 쓸 수 있음
import asyncio
import json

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
def api(monkeypatch):
    """타입캐스트 대신 정해 둔 답을 준다."""
    calls, answer = [], {"r": (200, b"mp3")}

    async def call(method, path, **kw):
        calls.append((path, kw.get("json")))
        return answer["r"]
    monkeypatch.setattr(T, "_call", call)
    monkeypatch.setattr(T, "VOICES", {})
    return calls, answer


def test_voices(api):
    calls, answer = api
    answer["r"] = (200, json.dumps([{"voice_id": f"tc_{i}", "voice_name": {"eng": "x", "kor": f"목소리{i:02}"}}
                                    for i in range(30)]).encode())
    asyncio.run(T.load_voices())
    assert len(T.VOICES) == 30 and len(T.search("")) == 25 and T.search("07") == ["목소리07"]


def test_synthesize(api, tmp_path):
    calls, answer = api
    T.VOICES["유라"] = "tc_yura"
    out = tmp_path / "a.mp3"
    asyncio.run(T.synthesize("안녕", "유라", str(out)))
    asyncio.run(T.synthesize("안녕", None, str(out)))
    assert out.read_bytes() == b"mp3" and [c[1]["voice_id"] for c in calls] == ["tc_yura", T.DEFAULT_VOICE]
    answer["r"] = (402, b"")
    with pytest.raises(T.LimitReached):
        asyncio.run(T.synthesize("안녕", None, str(out)))
    answer["r"] = (500, b"")
    with pytest.raises(RuntimeError, match="500"):
        asyncio.run(T.synthesize("안녕", None, str(out)))


def test_no_key(monkeypatch, tmp_path):
    monkeypatch.delenv("TYPECAST_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="TYPECAST_API_KEY"):
        asyncio.run(T.synthesize("안녕", None, str(tmp_path / "a.mp3")))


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
