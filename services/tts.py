# services/tts.py — /tts 문장 읽어주기: 글 다듬기 · 음성 파일 만들기 (패치노트에 넣지 않는 기능)
# 목소리 엔진은 아직 정하지 않았다 (규완님 선택 대기). 엔진은 ENGINES 에 async (text, voice, path) 함수로 넣고
# ENGINE 에 그 이름을 적으면 된다. ENGINE 이 None 이면 synthesize 가 RuntimeError 를 내고 /tts 는 "목소리를 만들지 못했어요" 로 끝난다.
import asyncio
import re
from typing import Awaitable, Callable, Optional

MAX_LEN = 200   # 한 번에 읽을 수 있는 글자 수
TIMEOUT = 20    # 엔진이 이 시간(초) 안에 파일을 못 만들면 실패

Engine = Callable[[str, Optional[str], str], Awaitable[None]]
ENGINES: dict[str, Engine] = {}   # 엔진 이름 → 만드는 함수
ENGINE: Optional[str] = None       # 지금 쓰는 엔진 (정해지면 채운다)


def clean(text: str, names: dict[int, str] | None = None) -> str:
    """디스코드 표기를 읽을 수 있는 말로: 멘션 → 이름, 링크 → '링크', 서버 이모지 → 이름."""
    names = names or {}
    text = re.sub(r"<@!?(\d+)>", lambda m: names.get(int(m.group(1)), "누군가"), text)
    text = re.sub(r"<@&\d+>|<#\d+>", "", text)
    text = re.sub(r"<a?:(\w+):\d+>", r"\1", text)
    text = re.sub(r"https?://\S+", "링크", text)
    text = re.sub(r"(.)\1{5,}", r"\1\1\1\1\1", text)   # ㅋㅋㅋㅋㅋㅋㅋㅋ… 는 다섯 번까지만
    return re.sub(r"\s+", " ", text).strip()[:MAX_LEN]


async def synthesize(text: str, path: str, voice: Optional[str] = None) -> str:
    """path 에 음성 파일을 만든다. 쓴 엔진 이름을 돌려준다. 엔진이 없거나 실패하면 RuntimeError."""
    fn = ENGINES.get(ENGINE) if ENGINE else None
    if fn is None:
        raise RuntimeError("TTS 엔진이 정해지지 않았어요")
    try:
        await asyncio.wait_for(fn(text, voice, path), TIMEOUT)
    except Exception as e:
        raise RuntimeError(f"TTS 실패({ENGINE}): {e!r}") from e
    return ENGINE
