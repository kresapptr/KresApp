"""Bagimsiz video: Runway text_to_video klibi + text_to_speech seslendirme uretir.
Ciktilar yetis-nakliye/out/ altina iner; is akisi bunlari artifact olarak yukler (repoya yazmaz).
MAX_CREDITS tavani asilacaksa hic istek atmaz."""
import json, os, sys, time, urllib.request, urllib.error

API = "https://api.dev.runwayml.com"
KEY = os.environ["RUNWAY_API_KEY"]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SPEC = json.load(open(os.path.join(HERE, "istek.json")))


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {KEY}", "X-Runway-Version": "2024-11-06",
                 "Content-Type": "application/json", "User-Agent": "video-bot"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        msg = e.read().decode()[:2000]
        print(f"HTTP {e.code} {method} {path}: {msg}")
        raise RuntimeError(msg)


def balance():
    try:
        return call("GET", "/v1/organization").get("creditBalance")
    except Exception:
        return None


def wait(tid):
    while True:
        time.sleep(6)
        t = call("GET", f"/v1/tasks/{tid}")
        if t.get("status") in ("SUCCEEDED", "FAILED", "CANCELLED"):
            return t


def main():
    os.makedirs(OUT, exist_ok=True)
    k = SPEC["klip"]
    est = 12 * k["sure"] + 10
    cap = int(os.environ.get("MAX_CREDITS", "150"))
    start = balance()
    log = {"bakiye_once": start}
    print(f"Bakiye {start}, tahmini {est}, tavan {cap}")
    if est > cap:
        sys.exit("Tahmin tavani asiyor, durdum.")
    # seslendirme (ucuz, once)
    s = SPEC["seslendirme"]; ok = 0
    for v in s["sesler"]:
        if ok >= s.get("adet", 1):
            break
        try:
            t = wait(call("POST", "/v1/text_to_speech", {"model": s["model"], "promptText": s["metin"],
                     "voice": {"type": "runway-preset", "presetId": v}})["id"])
        except Exception as e:
            log[f"ses-{v}"] = str(e)[:300]; continue
        if t["status"] == "SUCCEEDED":
            urllib.request.urlretrieve(t["output"][0], os.path.join(OUT, f"ses-{v}.mp3")); ok += 1
        else:
            log[f"ses-{v}"] = t.get("failure") or t.get("status")
    # klip
    t = wait(call("POST", "/v1/text_to_video", {"model": k["model"], "promptText": k["prompt"],
             "ratio": k["oran"], "duration": k["sure"]})["id"])
    if t["status"] == "SUCCEEDED":
        urllib.request.urlretrieve(t["output"][0], os.path.join(OUT, k["ad"] + ".mp4"))
    else:
        log["klip"] = t.get("failure") or t.get("failureCode") or t.get("status")
        print(json.dumps(t)[:1000])
    log["bakiye_sonra"] = balance()
    json.dump(log, open(os.path.join(OUT, "harcama.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(log, ensure_ascii=False))


main()
