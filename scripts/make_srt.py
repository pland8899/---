#!/usr/bin/env python3
"""faster-whisper로 오디오에서 SRT 자막을 만든다.

사용법: python3 scripts/make_srt.py audio.wav subs.srt [--language ko] [--model small]
"""
import argparse
import subprocess

import numpy as np
from faster_whisper import WhisperModel


def load_wav(path: str) -> np.ndarray:
    """ffmpeg로 16kHz 모노 float32 배열을 만든다.

    faster-whisper 내부 디코더(PyAV)는 버전에 따라 깨질 수 있어 직접 디코딩한다.
    """
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("audio")
    p.add_argument("srt")
    p.add_argument("--language", default="ko")
    p.add_argument("--model", default="small")
    args = p.parse_args()

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(load_wav(args.audio), language=args.language, vad_filter=True)

    with open(args.srt, "w", encoding="utf-8") as f:
        n = 0
        for seg in segments:
            text = seg.text.strip()
            if not text:
                continue
            n += 1
            f.write(f"{n}\n{ts(seg.start)} --> {ts(seg.end)}\n{text}\n\n")
    print(f"{n}개 자막 -> {args.srt}")


if __name__ == "__main__":
    main()
