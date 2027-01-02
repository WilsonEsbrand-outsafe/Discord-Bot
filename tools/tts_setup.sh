#!/usr/bin/env bash
# /tts 목소리(수퍼토닉 3) 설치 — 배포 끝에 부른다. 봇의 파이썬과 섞이지 않게 봇 폴더 옆 tts 폴더에 따로 둔다.
# 이미 깔려 있으면 건너뛴다. 실패해도 /tts 만 안 될 뿐 봇에는 영향이 없다.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
DIR="${TTS_HOME:-$(dirname "$(dirname "$HERE")")/tts}"
REPO="supertone-oss-archive/supertonic-3"
REV="aafc6e32416a594460b32413efc49d7fe4ce6d46"

echo "── /tts 설치 확인: $(uname -m), CPU $(nproc)개, $(python3 --version)"
free -m; df -h "$HOME" | tail -1

if [ ! -f "$DIR/ready" ]; then
  if [ "$(df -Pm "$HOME" | awk 'NR==2{print $4}')" -lt 3000 ]; then
    echo "::warning::/tts: 디스크 여유가 3GB 보다 적어 설치하지 않음"; exit 0
  fi
  mkdir -p "$DIR"
  if [ ! -x "$DIR/venv/bin/python" ]; then
    python3 -m venv "$DIR/venv" || { rm -rf "$DIR/venv"; pip install virtualenv --quiet && python3 -m virtualenv -q "$DIR/venv"; } \
      || { echo "::warning::/tts: 가상환경 만들기 실패"; exit 0; }
  fi
  "$DIR/venv/bin/python" -m pip install --quiet "supertonic==1.3.1" || { echo "::warning::/tts: 패키지 설치 실패"; exit 0; }
  "$DIR/venv/bin/python" - "$REPO" "$REV" "$DIR/model" <<'PY' || { echo "::warning::/tts: 모델 내려받기 실패"; exit 0; }
import sys
from huggingface_hub import snapshot_download
snapshot_download(sys.argv[1], revision=sys.argv[2], local_dir=sys.argv[3], allow_patterns=["onnx/*", "voice_styles/*"])
PY
  touch "$DIR/ready"
fi

# 실제로 한 문장 만들어 보고 걸린 시간 · 쓴 메모리를 남긴다
"$DIR/venv/bin/python" "$HERE/tts_worker.py" --check "$DIR/model" || echo "::warning::/tts: 시험 실패"
