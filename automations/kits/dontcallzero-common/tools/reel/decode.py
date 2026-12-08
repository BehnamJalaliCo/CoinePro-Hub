"""B64 lines -> raw/<name>.wav with exactly ONE WAV header (the WAV-header-double fix): the 3.8 answer is a WAV
container (+ a C2PA chunk after the data); we take ONLY the bytes of its 'data' chunk, never the header or the
trailing chunk as audio. 2.5 answers raw L16 PCM -> wrapped once."""
import base64, json, struct, sys, wave, os, re
os.makedirs("raw", exist_ok=True)
rep = {}
for fn in sys.argv[1:]:
    for ln in open(fn):
        if not ln.startswith("B64 "):
            continue
        _, name, mime, b64 = ln.rstrip("\n").split(" ", 3)
        b = base64.b64decode(b64)
        info = {"mime": mime, "bytes": len(b)}
        if b[:4] == b"RIFF" and b[8:12] == b"WAVE":
            pos, fmt, data, others = 12, None, None, []
            while pos + 8 <= len(b):
                cid, size = b[pos:pos+4], struct.unpack("<I", b[pos+4:pos+8])[0]
                body = b[pos+8:pos+8+size]
                if cid == b"fmt ":
                    fmt = struct.unpack("<HHIIHH", body[:16])
                elif cid == b"data":
                    data = body
                    info["data_size_field"] = size
                    info["data_size_real"] = len(body)
                else:
                    others.append((cid.decode("latin1"), size))
                pos += 8 + size + (size & 1)
            info["fmt"] = fmt
            info["other_chunks"] = others
            ch, rate, bits = fmt[1], fmt[2], fmt[5]
            pcm = data
        else:
            m = re.search(r"rate=(\d+)", mime)
            ch, rate, bits, pcm = 1, int(m.group(1)) if m else 24000, 16, b
            info["raw_pcm"] = True
        with wave.open(f"raw/{name}.wav", "wb") as w:
            w.setnchannels(ch); w.setsampwidth(bits // 8); w.setframerate(rate); w.writeframes(pcm)
        info["seconds"] = round(len(pcm) / (rate * ch * bits / 8), 3)
        rep[name] = info
json.dump(rep, open("decode.json", "w"), indent=1)
for k, v in rep.items():
    print(k, v["seconds"], v.get("other_chunks"), v.get("data_size_field"), v.get("data_size_real"))
