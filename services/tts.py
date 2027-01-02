# services/tts.py — /tts 문장 읽어주기: 글 다듬기 · 음성 파일 만들기 (패치노트에 넣지 않는 기능)
# 목소리는 구글 클라우드 Text-to-Speech 의 WaveNet (한 달 400만 자 무료, 넘으면 카드로 청구된다).
# 그래서 한 달에 보낸 글자 수를 직접 세고 MONTHLY_CAP 에 닿으면 다음 달까지 멈춘다. 키는 환경변수 GOOGLE_TTS_API_KEY.
import asyncio
import base64
import datetime
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

import aiohttp

MAX_LEN = 200   # 한 번에 읽을 수 있는 글자 수
TIMEOUT = 20    # 구글이 이 시간(초) 안에 답하지 않으면 실패
MONTHLY_CAP = 3_500_000   # 무료 한도(400만 자)보다 넉넉히 아래. WaveNet 이 아닌 목소리로 바꾸면 한도도 달라진다
VOICE = "ko-KR-Wavenet-A"
URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
USAGE_DB = Path(__file__).resolve().parent.parent / "data" / "tts_usage.sqlite3"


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


def _month() -> str:
    """구글 청구 월은 미국 태평양 시간 기준이다."""
    return datetime.datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m")


def reserve(n: int) -> None:
    """이번 달 쓴 글자 수에 n 을 더한다. 한도를 넘으면 더하지 않고 LimitReached. 보내기 전에 부른다 (실패해도 돌려주지 않는다)."""
    USAGE_DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(USAGE_DB, timeout=10)) as con, con:
        con.execute("CREATE TABLE IF NOT EXISTS usage (month TEXT PRIMARY KEY, chars INTEGER NOT NULL)")
        m = _month()
        con.execute("INSERT OR IGNORE INTO usage VALUES (?, 0)", (m,))
        cur = con.execute("UPDATE usage SET chars = chars + ? WHERE month = ? AND chars + ? <= ?", (n, m, n, MONTHLY_CAP))
        if cur.rowcount == 0:
            raise LimitReached("이번 달 TTS 무료 글자 수를 다 썼어요")


async def _request(text: str, key: str) -> bytes:
    body = {"input": {"text": text}, "voice": {"languageCode": "ko-KR", "name": VOICE},
            "audioConfig": {"audioEncoding": "OGG_OPUS"}}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TIMEOUT)) as s:
        async with s.post(URL, json=body, headers={"X-Goog-Api-Key": key}) as r:
            if r.status != 200:
                raise RuntimeError(f"HTTP {r.status}: {(await r.text())[:300]}")
            return base64.b64decode((await r.json())["audioContent"])


async def synthesize(text: str, path: str) -> None:
    """path 에 음성 파일을 만든다. 한도를 다 썼으면 LimitReached, 그 밖의 실패는 RuntimeError."""
    key = os.getenv("GOOGLE_TTS_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GOOGLE_TTS_API_KEY 가 없어요")
    try:
        await asyncio.to_thread(reserve, len(text))
        data = await _request(text, key)
    except LimitReached:
        raise
    except Exception as e:
        raise RuntimeError(f"TTS 실패: {e!r}") from e
    Path(path).write_bytes(data)
