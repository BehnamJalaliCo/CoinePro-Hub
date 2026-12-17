#!/usr/bin/env python3
"""Run faster-whisper large-v3 (language='en') on all voice/*.ogg lines in ~24s batches for 5x speed."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

SR = 16000
GAP_S = 1.2


def load16k(path: Path) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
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
        model = WhisperModel(model_dir, device="cpu", compute_type="int8", cpu_threads=4)

        # Load all audio & group into <=25s batches separated by 1.2s silence
        loaded = []
        for item in items:
            ogg = root / "voice" / f"{item['name']}.ogg"
            sig = load16k(ogg)
            loaded.append((item, sig, len(sig) / SR))

        batches = []
        cur = []
        cur_dur = 0.0
        for entry in loaded:
            d = entry[2]
            add = d + (GAP_S if cur else 0.0)
            if cur and cur_dur + add > 25.0:
                batches.append(cur)
                cur = [entry]
                cur_dur = d
            else:
                cur.append(entry)
                cur_dur += add
        if cur:
            batches.append(cur)

        print(f"Running ASR on {len(items)} lines in {len(batches)} batches...", flush=True)
        gap_arr = np.zeros(int(GAP_S * SR), dtype=np.float32)
        out = []

        for bi, batch in enumerate(batches, 1):
            pieces = []
            spans = []
            t_pos = 0.0
            for idx, (item, sig, dur) in enumerate(batch):
                if idx > 0:
                    pieces.append(gap_arr)
                    t_pos += GAP_S
                pieces.append(sig)
                spans.append((item, dur, t_pos, t_pos + dur))
                t_pos += dur
            buf = np.concatenate(pieces)

            segs, _ = model.transcribe(
                buf,
                language="en",
                beam_size=1,
                best_of=1,
                word_timestamps=True,
                vad_filter=False,
                condition_on_previous_text=False,
            )
            all_words = []
            for s in segs:
                for w in s.words or []:
                    all_words.append({
                        "w": w.word.strip(),
                        "s": float(w.start),
                        "e": float(w.end),
                        "p": float(w.probability),
                    })

            for item, dur, t0, t1 in spans:
                words = []
                for w in all_words:
                    mid = 0.5 * (w["s"] + w["e"])
                    if (t0 - 0.35) <= mid <= (t1 + 0.35) and w["w"]:
                        ws = max(0.0, min(dur, w["s"] - t0))
                        we = max(ws + 0.04, min(dur, w["e"] - t0))
                        words.append({
                            "w": w["w"],
                            "s": round(ws, 3),
                            "e": round(we, 3),
                            "p": round(w["p"], 3),
                        })
                out.append({
                    "name": item["name"],
                    "speaker": item["name"].split("_")[1],
                    "script_text": item["text"],
                    "asr_text": " ".join(w["w"] for w in words),
                    "duration": round(dur, 4),
                    "asr_words": words,
                })
            print(f"Batch {bi}/{len(batches)} done ({len(out)}/{len(items)} lines)", flush=True)

        out_dir = root / "build"
        out_dir.mkdir(exist_ok=True)
        json.dump(out, open(out_dir / "asr_raw.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("Saved build/asr_raw.json", flush=True)


if __name__ == "__main__":
    main()
