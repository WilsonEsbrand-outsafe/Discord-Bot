# services/tts.py — /tts 문장 읽어주기: 글 다듬기 · 음성 파일 만들기 (패치노트에 넣지 않는 기능)
# 목소리는 봇 서버에서 직접 만드는 수퍼토닉 3 (가입 · 키 · 글자 수 제한 없음). 설치는 tools/tts_setup.sh 가 배포 때 한다.
# 봇이 멈추지 않게 tools/tts_worker.py 를 별도 프로세스로 켜서 시키고, IDLE 초 동안 안 쓰면 꺼서 메모리를 돌려준다.
import asyncio
import json
import os
import re
from pathlib import Path
from typing import Optional

MAX_LEN = 200       # 한 번에 읽을 수 있는 글자 수
START_TIMEOUT = 90  # 모델을 켜는 데 기다리는 시간(초)
TIMEOUT = 60        # 한 문장을 만드는 데 기다리는 시간(초)
IDLE = 300

HOME = Path(os.getenv("TTS_HOME") or Path(__file__).resolve().parents[2] / "tts")   # 봇 폴더 바로 옆 (설치 스크립트와 같은 자리)
WORKER = Path(__file__).resolve().parent.parent / "tools" / "tts_worker.py"

VOICES = {**{f"여자 {i}": f"F{i}" for i in range(1, 6)}, **{f"남자 {i}": f"M{i}" for i in range(1, 6)}}   # 고르는 이름 → 수퍼토닉 목소리
DEFAULT_VOICE = "여자 1"


def clean(text: str, names: dict[int, str] | None = None) -> str:
    """디스코드 표기를 읽을 수 있는 말로: 멘션 → 이름, 링크 → '링크', 서버 이모지 → 이름."""
    names = names or {}
    text = re.sub(r"<@!?(\d+)>", lambda m: names.get(int(m.group(1)), "누군가"), text)
    text = re.sub(r"<@&\d+>|<#\d+>", "", text)
    text = re.sub(r"<a?:(\w+):\d+>", r"\1", text)
    text = re.sub(r"https?://\S+", "링크", text)
    text = re.sub(r"(.)\1{5,}", r"\1\1\1\1\1", text)   # ㅋㅋㅋㅋㅋㅋㅋㅋ… 는 다섯 번까지만
    return re.sub(r"\s+", " ", text).strip()[:MAX_LEN]


class Engine:
    """목소리 프로세스 하나. 모든 서버가 같이 쓰고 한 번에 한 문장씩 만든다."""

    def __init__(self):
        self.proc: Optional[asyncio.subprocess.Process] = None
        self.lock = asyncio.Lock()
        self.timer: Optional[asyncio.TimerHandle] = None

    def _command(self) -> list[str]:
        if not (HOME / "ready").exists():
            raise RuntimeError("TTS 가 아직 설치되지 않았어요")
        return [str(HOME / "venv" / "bin" / "python"), str(WORKER), str(HOME / "model")]

    async def _answer(self, timeout: float) -> None:
        line = await asyncio.wait_for(self.proc.stdout.readline(), timeout)
        if not line:
            raise RuntimeError("목소리 프로세스가 꺼졌어요")
        r = json.loads(line)
        if not r["ok"]:
            raise ValueError(r["error"])

    async def _start(self) -> None:
        self.proc = await asyncio.create_subprocess_exec(
            *self._command(), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, env={**os.environ, "MALLOC_ARENA_MAX": "2"})
        try:
            await self._answer(START_TIMEOUT)
        except ValueError as e:   # 켜지 못함 (메모리 부족 등)
            raise RuntimeError(str(e)) from e

    async def make(self, text: str, voice: str, path: str) -> None:
        async with self.lock:
            if self.timer:
                self.timer.cancel()
            try:
                if self.proc is None or self.proc.returncode is not None:
                    await self._start()
                self.proc.stdin.write((json.dumps({"text": text, "voice": voice, "path": path}) + "\n").encode())
                await self.proc.stdin.drain()
                await self._answer(TIMEOUT)
            except ValueError:   # 이 문장만 실패 — 프로세스는 계속 쓴다
                raise
            except BaseException:
                self.stop()
                raise
            finally:
                self.timer = asyncio.get_running_loop().call_later(IDLE, self._idle)

    def _idle(self) -> None:
        if not self.lock.locked():
            self.stop()

    def stop(self) -> None:
        if self.timer:
            self.timer.cancel()
        if self.proc and self.proc.returncode is None:
            self.proc.kill()
        self.proc = None


ENGINE: Optional[Engine] = None


async def synthesize(text: str, voice: str, path: str) -> None:
    """path 에 wav 를 만든다. 안 되면 RuntimeError."""
    global ENGINE
    if ENGINE is None:
        ENGINE = Engine()
    try:
        await ENGINE.make(text, VOICES.get(voice, VOICES[DEFAULT_VOICE]), path)
    except Exception as e:
        raise RuntimeError(f"TTS 실패: {e!r}") from e


def stop() -> None:
    if ENGINE:
        ENGINE.stop()
