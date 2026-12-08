"""Shared helpers (numpy only): read/write 16-bit mono WAV, the craft's simple autocorrelation f0 (60-300 Hz)."""
import wave
import numpy as np
def rd(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0, w.getframerate()
def wr(p, x, sr=48000):
    y = np.clip(np.round(x * 32767.0), -32768, 32767).astype(np.int16)
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes())
def f0_track(x, sr=48000):
    x16 = x[::3]; sr16 = sr // 3
    n = int(0.04 * sr16); hop = int(0.01 * sr16); out = []
    lo, hi = int(sr16 / 300), int(sr16 / 60)
    for a in range(0, len(x16) - n, hop):
        f = x16[a:a+n] - x16[a:a+n].mean(); e = float((f * f).sum())
        if e < 1e-4 * n * 0.01 or 20*np.log10(np.sqrt(e/n)+1e-9) < -35:
            continue
        ac = np.correlate(f, f, "full")[n-1:]; ac /= ac[0] + 1e-9
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.5:
            out.append(sr16 / k)
    return np.array(out)
