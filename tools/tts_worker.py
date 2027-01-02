# tools/tts_worker.py — /tts 목소리 만드는 별도 프로세스 (수퍼토닉 3). tts/venv 의 파이썬으로 services/tts.py 가 켠다.
# 봇과 따로 돌아서, 목소리를 만드는 동안 봇이 멈추지 않고 꺼지면 쓰던 메모리도 돌려준다.
# 한 줄에 JSON 하나: {"text","voice","path"} → {"ok":true} 또는 {"ok":false,"error"}. 입력이 끊기면(봇이 꺼지면) 끝난다.
import json
import os
import resource
import sys
import time

MEM_LIMIT = 1400 * 1024 * 1024   # 이보다 많이 쓰려 하면 이 프로세스 안에서 실패한다 (서버 전체 메모리가 바닥나지 않게)
MIN_FREE_MB = 1500               # 켤 때 서버에 남아 있어야 하는 메모리


def free_mb() -> int:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    return 0


def load(model_dir: str):
    if free_mb() < MIN_FREE_MB:
        raise RuntimeError(f"메모리 부족: {free_mb()}MB 남음, {MIN_FREE_MB}MB 필요")
    os.nice(10)   # 봇이 먼저 CPU 를 쓴다
    resource.setrlimit(resource.RLIMIT_DATA, (MEM_LIMIT, MEM_LIMIT))
    from supertonic import TTS
    threads = max(1, min(2, (os.cpu_count() or 1) - 1))
    return TTS(model="supertonic-3", model_dir=model_dir, auto_download=False,
               intra_op_num_threads=threads, inter_op_num_threads=1)


def make(tts, text: str, voice: str, path: str) -> float:
    """path 에 wav 를 만들고 길이(초)를 돌려준다. 모델이 못 읽는 글자(이모지 등)는 뺀다."""
    _, bad = tts.model.text_processor.validate_text(text)
    text = "".join(" " if c in bad else c for c in text).strip()
    if not any(c.isalnum() for c in text):
        raise ValueError("읽을 글자 없음")
    wav, dur = tts.synthesize(text, voice_style=tts.get_voice_style(voice), lang="ko")
    tts.save_audio(wav, path)
    return float(dur[0])


def check(model_dir: str) -> None:
    t0 = time.time()
    tts = load(model_dir)
    t1 = time.time()
    path = f"/tmp/tts-check-{os.getpid()}.wav"
    try:
        sec = make(tts, "안녕하세요, 키코입니다. 오늘 경기도 힘내 봐요!", "F1", path)
    finally:
        if os.path.exists(path):
            os.remove(path)
    print(f"[TTS] 켜기 {t1 - t0:.1f}초, {sec:.1f}초짜리 음성을 {time.time() - t1:.1f}초에 만듦, "
          f"최대 메모리 {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}MB")


def main(model_dir: str) -> None:
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)   # 라이브러리가 화면에 찍는 글이 답에 섞이지 않게

    def say(**kw):
        out.write(json.dumps(kw, ensure_ascii=False) + "\n")
        out.flush()

    try:
        tts = load(model_dir)
    except Exception as e:
        return say(ok=False, error=repr(e))
    say(ok=True)
    for line in sys.stdin:
        try:
            r = json.loads(line)
            make(tts, r["text"], r["voice"], r["path"])
            say(ok=True)
        except Exception as e:
            say(ok=False, error=repr(e))


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        check(sys.argv[2])
    else:
        main(sys.argv[1])
