#!/usr/bin/env python3
"""Run faster-whisper large-v3 (language='en') on all voice/*.ogg lines."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def load16k(path: Path) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()



def _studio_asr_slot():
    """Hold one slot per studio before loading a model, including copied weights."""
    import contextlib
    import fcntl
    import os

    @contextlib.contextmanager
    def hold():
        path = "/home/studio/kits/prochart-reels"
        if not os.path.isdir(path):  # standalone kit outside a studio
            yield
            return
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    return hold()


def main() -> None:
    with _studio_asr_slot():
        root = Path(__file__).resolve().parent.parent
        model_dir = sys.argv[1]
        items = json.load(open(root / "voice" / "items.json", encoding="utf-8"))
        model = WhisperModel(model_dir, device="cpu", compute_type="int8", cpu_threads=8)

        out = []
        for item in items:
            ogg = root / "voice" / f"{item['name']}.ogg"
            audio = load16k(ogg)
            dur = len(audio) / 16000.0
            segs, info = model.transcribe(
                audio,
                language="en",
                beam_size=5,
                word_timestamps=True,
                vad_filter=False,
                condition_on_previous_text=False,
            )
            words = []
            texts = []
            for s in segs:
                texts.append(s.text.strip())
                for w in s.words or []:
                    words.append({
                        "w": w.word.strip(),
                        "s": round(float(w.start), 3),
                        "e": round(float(w.end), 3),
                        "p": round(float(w.probability), 3),
                    })
            out.append({
                "name": item["name"],
                "speaker": item["name"].split("_")[1],
                "script_text": item["text"],
                "asr_text": " ".join(texts),
                "duration": round(dur, 4),
                "asr_words": words,
            })
            print(f"{item['name']}: dur={dur:.3f}s words={len(words)} | { ' '.join(w['w'] for w in words) }")

        out_dir = root / "build"
        out_dir.mkdir(exist_ok=True)
        json.dump(out, open(out_dir / "asr_raw.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("Saved build/asr_raw.json")


if __name__ == "__main__":
    main()
