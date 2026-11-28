"""Runway API ile kısa dikey klip üretir.

istek.json'daki her sahne için out/<ad>.mp4 yoksa üretir. Harcamayı
kredi bakiyesinden ölçer ve harcama.json'a yazar. MAX_CREDITS bütçe tavanıdır:
tahmini toplam bunu aşarsa hiç istek atmadan durur.
"""
import json, os, sys, time, urllib.request, urllib.error

API = "https://api.dev.runwayml.com"
KEY = os.environ["RUNWAY_API_KEY"]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CREDITS_PER_SEC = {"gen4.5": 12}


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {KEY}", "X-Runway-Version": "2024-11-06",
                 "Content-Type": "application/json", "User-Agent": "kresapp-bot"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} {method} {path}: {e.read().decode()[:2000]}")
        raise


def balance():
    try:
        return call("GET", "/v1/organization").get("creditBalance")
    except Exception:
        return None


def main():
    spec = json.load(open(os.path.join(HERE, "istek.json")))
    os.makedirs(OUT, exist_ok=True)
    todo = [s for s in spec["sahneler"] if not os.path.exists(os.path.join(OUT, s["ad"] + ".mp4"))]
    est = sum(CREDITS_PER_SEC.get(s.get("model", "gen4.5"), 40) * s.get("sure", 5) for s in todo)
    cap = int(os.environ.get("MAX_CREDITS", "200"))
    start = balance()
    print(f"Bakiye: {start} kredi. Üretilecek: {len(todo)} sahne, tahmini {est} kredi, tavan {cap}.")
    if est > cap:
        sys.exit(f"Tahmini harcama tavanı aşıyor ({est} > {cap}), durdum.")
    if start is not None and start < est:
        sys.exit(f"Bakiye yetersiz ({start} < {est}). Kredi dev.runwayml.com hesabına yüklenmeli.")
    log_path = os.path.join(HERE, "harcama.json")
    log = json.load(open(log_path)) if os.path.exists(log_path) else []
    for s in todo:
        body = {"model": s.get("model", "gen4.5"), "promptText": s["prompt"],
                "ratio": s.get("oran", "720:1280"), "duration": s.get("sure", 5)}
        print("İstek:", s["ad"])
        try:
            task = call("POST", "/v1/text_to_video", body)
        except Exception:
            log.append({"ad": s["ad"], "durum": "istek reddedildi"}); continue
        tid = task["id"]
        while True:
            time.sleep(8)
            t = call("GET", f"/v1/tasks/{tid}")
            st = t.get("status")
            if st in ("SUCCEEDED", "FAILED", "CANCELLED"):
                break
        if st != "SUCCEEDED":
            print("Başarısız:", json.dumps(t)[:1500])
            log.append({"ad": s["ad"], "durum": st, "neden": t.get("failure") or t.get("failureCode")}); continue
        urllib.request.urlretrieve(t["output"][0], os.path.join(OUT, s["ad"] + ".mp4"))
        log.append({"ad": s["ad"], "durum": "tamam", "kredi": body["duration"] * CREDITS_PER_SEC.get(body["model"], 0)})
        print("Tamam:", s["ad"])
    end = balance()
    log.append({"bakiye_once": start, "bakiye_sonra": end, "zaman": time.strftime("%Y-%m-%d %H:%M")})
    json.dump(log, open(log_path, "w"), ensure_ascii=False, indent=1)
    print(f"Bakiye: {start} -> {end}")


main()
