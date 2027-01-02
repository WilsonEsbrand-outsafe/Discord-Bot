# services/tts.py — /tts 문장 읽어주기: 글 다듬기 · 음성 파일 만들기 (패치노트에 넣지 않는 기능)
# 목소리는 타입캐스트 API (무료 요금제: 한 달 15,000자 · 카드 없음 · 출처 표시 필요 · 비상업). 키는 환경변수 TYPECAST_API_KEY.
# 공식 SDK 는 파이썬 3.11 부터라 (봇 서버는 3.10) aiohttp 로 바로 부른다.
import json
import os
import re
from pathlib import Path

import aiohttp

MAX_LEN = 200   # 한 번에 읽을 수 있는 글자 수
TIMEOUT = 30    # 타입캐스트가 이 시간(초) 안에 답하지 않으면 실패
API = "https://api.typecast.ai"
MODEL = "ssfm-v30"
DEFAULT_VOICE = "tc_672c5f5ce59fac2a48faeaee"   # 목소리를 안 고르면 쓰는 것 (타입캐스트 문서의 기본 예시)
CREDIT = "목소리: 타입캐스트 (https://typecast.ai)"

VOICES: dict[str, str] = {}   # 한국어 이름 → 목소리 ID (load_voices 가 채운다)


class LimitReached(RuntimeError):
    """이번 달 무료 글자 수를 다 썼다."""


def clean(text: str, names: dict[int, str] | None = None) -> str:
    """디스코드 표기를 읽을 수 있는 말로: 멘션 → 이름, 링크 → '링크', 서버 이모지 → 이름."""
    names = names or {}
    text = re.sub(r"<@!?(\d+)>", lambda m: names.get(int(m.group(1)), "누군가"), text)
    text = re.sub(r"<@&\d+>|<#\d+>", "", text)
    text = re.sub(r"<a?:(\w+):\d+>", r"\1", text)
    text = re.sub(r"https?://\S+", "링크", text)
    text = re.sub(r"(.)\1{5,}", r"\1\1\1\1\1", text)   # ㅋㅋㅋㅋㅋㅋㅋㅋ… 는 다섯 번까지만
    return re.sub(r"\s+", " ", text).strip()[:MAX_LEN]


async def _call(method: str, path: str, **kw) -> tuple[int, bytes]:
    key = os.getenv("TYPECAST_API_KEY", "").strip()
    if not key:
        raise RuntimeError("TYPECAST_API_KEY 가 없어요")
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TIMEOUT)) as s:
        async with s.request(method, API + path, headers={"X-API-KEY": key}, **kw) as r:
            return r.status, await r.read()


async def load_voices() -> None:
    """고를 수 있는 목소리 목록을 받아 둔다."""
    status, body = await _call("GET", "/v3/voices", params={"model": MODEL})
    if status != 200:
        raise RuntimeError(f"HTTP {status}: {body[:200]!r}")
    found = {v["voice_name"]["kor"]: v["voice_id"] for v in json.loads(body)}
    VOICES.clear()
    VOICES.update(sorted(found.items()))


def search(word: str) -> list[str]:
    """이름에 word 가 들어간 목소리 (디스코드 자동완성은 25개까지)."""
    return [n for n in VOICES if word.strip() in n][:25]


async def synthesize(text: str, voice: str | None, path: str) -> None:
    """path 에 mp3 를 만든다. 무료 글자 수를 다 썼으면 LimitReached, 그 밖의 실패는 RuntimeError."""
    body = {"text": text, "voice_id": VOICES.get(voice, DEFAULT_VOICE), "model": MODEL, "language": "kor",
            "output": {"audio_format": "mp3"}}
    try:
        status, data = await _call("POST", "/v1/text-to-speech", json=body)
    except Exception as e:
        raise RuntimeError(f"TTS 실패: {e!r}") from e
    if status == 402:
        raise LimitReached("이번 달 TTS 무료 글자 수를 다 썼어요")
    if status != 200:
        raise RuntimeError(f"TTS 실패: HTTP {status}: {data[:200]!r}")
    Path(path).write_bytes(data)
