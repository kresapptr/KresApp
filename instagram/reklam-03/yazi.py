"""Üretilen kliplerin konuşmasını Whisper ile yazıya döker (Türkçe kontrolü)."""
import glob, json, os
from faster_whisper import WhisperModel
HAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ham")
m = WhisperModel("small", device="cpu", compute_type="int8")
res = {}
for f in sorted(glob.glob(os.path.join(HAM, "*.mp4"))):
    segs, info = m.transcribe(f, language="tr", word_timestamps=True)
    segs = list(segs)
    res[os.path.basename(f)] = {
        "metin": " ".join(s.text.strip() for s in segs),
        "kelimeler": [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for s in segs for w in (s.words or [])]}
json.dump(res, open(os.path.join(HAM, "yazi.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v["metin"] for k, v in res.items()}, ensure_ascii=False, indent=1))
