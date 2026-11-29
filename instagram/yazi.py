"""Üretilen kliplerin konuşmasını Whisper ile yazıya döker (Türkçe kontrolü)."""
import glob, json, os, subprocess
import numpy as np
from faster_whisper import WhisperModel
import sys
HAM = os.path.join(os.path.abspath(sys.argv[1]), "ham")
m = WhisperModel("small", device="cpu", compute_type="int8")

old = json.load(open(os.path.join(HAM, "yazi.json"))) if os.path.exists(os.path.join(HAM, "yazi.json")) else {}
res = dict(old)
for f in sorted(glob.glob(os.path.join(HAM, "*.mp4"))):
    if os.path.basename(f) in old:
        continue
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    segs, info = m.transcribe(np.frombuffer(raw, np.float32), language="tr", word_timestamps=True)
    segs = list(segs)
    res[os.path.basename(f)] = {
        "metin": " ".join(s.text.strip() for s in segs),
        "kelimeler": [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for s in segs for w in (s.words or [])]}
json.dump(res, open(os.path.join(HAM, "yazi.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v["metin"] for k, v in res.items()}, ensure_ascii=False, indent=1))
