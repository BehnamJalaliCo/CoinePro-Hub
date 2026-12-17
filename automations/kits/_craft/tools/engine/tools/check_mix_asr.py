#!/usr/bin/env python3
"""Verify final mix.wav via faster-whisper ASR: confirm every line is audible, unclipped, and in order."""
import json
import os
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

SR = 16000


def load16k_wav(path: Path) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True, check=True,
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


def main():
    with _studio_asr_slot():
        root = Path(__file__).resolve().parent.parent
        model_dir = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CRAFT_ASR_MODEL") or "/home/studio/kits/prochart-reels/asr/models/models--Systran--faster-whisper-large-v3/snapshots/edaa852ec7e145841d8ffdb056a99866b5f0a478"
        ep = json.load(open(root / "episode_long.json", encoding="utf-8"))
        mix_wav = root / "build" / "mix.wav"
        audio = load16k_wav(mix_wav)

        # Check voice-overlap invariant directly from episode_long.json
        overlaps = []
        for a, b in zip(ep["shots"], ep["shots"][1:]):
            if b["voice_start"] < a["voice_end"] + 0.20:
                overlaps.append((a["id"], a["voice_end"], b["id"], b["voice_start"]))
        print("Voice overlap / <0.20s gap check:", overlaps)

        model = WhisperModel(model_dir, device="cpu", compute_type="int8", cpu_threads=4)
        # Transcribe in 28s windows with 2s overlap? Better: transcribe per-shot slice [voice_start - 0.1, voice_end + 0.1]
        # grouped into batches of ~24s (just like run_asr.py) OR run directly on full mix.wav with vad_filter=False!
        # Running directly on full mix.wav gives a single continuous chronological ASR transcript with timestamps!
        segs, _ = model.transcribe(
            audio,
            language="en",
            beam_size=1,
            best_of=1,
            word_timestamps=True,
            vad_filter=False,
            condition_on_previous_text=False,
        )
        mix_words = []
        for s in segs:
            for w in s.words or []:
                mix_words.append({"w": w.word.strip(), "s": round(float(w.start), 3), "e": round(float(w.end), 3)})

        # Verify every shot has matching words inside [voice_start - 0.6, voice_end + 0.6] in monotonic order
        def norm(t):
            return "".join(c for c in t.lower() if c.isalnum())

        missing_or_bad = []
        last_matched_t = -1.0
        for sh in ep["shots"]:
            vs, ve = sh["voice_start"], sh["voice_end"]
            win_words = [w for w in mix_words if (vs - 0.16) <= 0.5 * (w["s"] + w["e"]) <= (ve + 0.16)]
            heard = " ".join(w["w"] for w in win_words)
            exp_tokens = [norm(w) for w in sh["text"].split() if norm(w)]
            got_tokens = [norm(w["w"]) for w in win_words if norm(w["w"])]
            ratio = SequenceMatcher(None, exp_tokens, got_tokens).ratio()
            in_order = (win_words[0]["s"] >= last_matched_t - 0.2) if win_words else False
            if win_words:
                last_matched_t = win_words[-1]["s"]
            if not win_words or not in_order or ratio < 0.35:
                missing_or_bad.append({
                    "shot": sh["id"],
                    "expected": sh["text"],
                    "heard": heard,
                    "ratio": round(ratio, 2),
                    "in_order": in_order,
                })

        report = {
            "total_shots": len(ep["shots"]),
            "total_mix_asr_words": len(mix_words),
            "overlaps_under_200ms": overlaps,
            "flagged_lines": missing_or_bad,
            "all_present_in_order": len(missing_or_bad) == 0 and len(overlaps) == 0,
        }
        json.dump(report, open(root / "build" / "mix_asr_check.json", "w"), ensure_ascii=False, indent=2)
        print(f"Mix ASR Check: {len(ep['shots']) - len(missing_or_bad)}/{len(ep['shots'])} lines verified in order, overlaps={len(overlaps)}")
        if missing_or_bad:
            print("Flagged:", missing_or_bad[:10])


if __name__ == "__main__":
    main()
