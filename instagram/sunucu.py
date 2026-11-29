"""Konuşan sunuculu reklam için ham malzemeyi Runway API ile üretir.

Adımlar (çıktısı varsa atlanır, yani yeniden çalıştırmak güvenli):
 1. gen4_image ile gerçekçi sunucu fotoğrafı -> ham/sunucu.png
 2. veo3.1_fast image_to_video, sesli, Türkçe replik -> ham/klip-N.mp4
 3. Yedek: aynı fotoğraftan avatar + avatar_videos (metinden ses) -> ham/avatar.mp4
Toplam tahmini harcama MAX_CREDITS'i aşarsa istek atmadan durur.
"""
import base64, json, os, sys, time, urllib.request, urllib.error

API = "https://api.dev.runwayml.com"
KEY = os.environ["RUNWAY_API_KEY"]
HERE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
HAM = os.path.join(HERE, "ham")
SPEC = json.load(open(os.path.join(HERE, "senaryo.json")))
LOG = []


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {KEY}", "X-Runway-Version": "2024-11-06",
                 "Content-Type": "application/json", "User-Agent": "kresapp-bot"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        msg = e.read().decode()[:2000]
        print(f"HTTP {e.code} {method} {path}: {msg}")
        LOG.append({"hata": f"{e.code} {path}", "mesaj": msg})
        raise


def wait(tid):
    while True:
        time.sleep(8)
        t = call("GET", f"/v1/tasks/{tid}")
        if t.get("status") in ("SUCCEEDED", "FAILED", "CANCELLED"):
            return t


def balance():
    try:
        return call("GET", "/v1/organization").get("creditBalance")
    except Exception:
        return None


def data_uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def step(name, fn):
    try:
        fn()
        LOG.append({"adim": name, "durum": "tamam"})
    except Exception as e:  # bir adımın hatası diğerlerini durdurmasın
        print("Adım başarısız:", name, e)
        LOG.append({"adim": name, "durum": "hata", "neden": str(e)[:500]})


def foto():
    out = os.path.join(HAM, "sunucu.png")
    if os.path.exists(out):
        return
    t = wait(call("POST", "/v1/text_to_image", {
        "model": "gen4_image", "promptText": SPEC["foto_prompt"], "ratio": "720:1280"})["id"])
    if t["status"] != "SUCCEEDED":
        raise RuntimeError(json.dumps(t)[:800])
    urllib.request.urlretrieve(t["output"][0], out)
    # Veo/Avatar için 5 MB altı JPEG
    from PIL import Image
    Image.open(out).convert("RGB").save(os.path.join(HAM, "sunucu.jpg"), quality=92)


def klipler():
    img = data_uri(os.path.join(HAM, "sunucu.jpg"), "image/jpeg")
    for i, k in enumerate(SPEC["klipler"], 1):
        out = os.path.join(HAM, k.get("ad", f"klip-{i}") + ".mp4")
        if os.path.exists(out):
            continue
        body = {"model": SPEC.get("veo_model", "veo3.1_fast"),
                "promptImage": [{"uri": img, "position": "first"}],
                "promptText": k["prompt"], "ratio": "720:1280",
                "duration": 8, "audio": True,
                "negativePrompt": "subtitles, captions, text on screen, music, children, distorted face"}
        print("Veo isteği:", i)
        t = wait(call("POST", "/v1/image_to_video", body)["id"])
        if t["status"] != "SUCCEEDED":
            LOG.append({"klip": i, "durum": t["status"], "neden": t.get("failure") or t.get("failureCode")})
            print("Başarısız:", json.dumps(t)[:800]); continue
        urllib.request.urlretrieve(t["output"][0], out)


def avatar():
    out = os.path.join(HAM, "avatar.mp4")
    if os.path.exists(out) or not SPEC.get("avatar"):
        return
    a = SPEC["avatar"]
    av = call("POST", "/v1/avatars", {
        "name": "KresApp Sunucu", "referenceImage": data_uri(os.path.join(HAM, "sunucu.jpg"), "image/jpeg"),
        "personality": "Sıcak, güven veren bir anaokulu müdürü. Türkçe konuşur.",
        "voice": {"type": "runway-live-preset", "presetId": a["ses"]}})
    aid = av["id"]
    for _ in range(90):
        st = call("GET", f"/v1/avatars/{aid}").get("status")
        if st in ("READY", "FAILED"):
            break
        time.sleep(10)
    if st != "READY":
        raise RuntimeError("avatar hazır olmadı: " + str(st))
    t = wait(call("POST", "/v1/avatar_videos", {
        "model": "gwm1_avatars", "avatar": {"type": "custom", "avatarId": aid},
        "speech": {"type": "text", "text": a["metin"], "voice": {"type": "preset", "presetId": a["ses"]}}})["id"])
    if t["status"] != "SUCCEEDED":
        raise RuntimeError(json.dumps(t)[:800])
    urllib.request.urlretrieve(t["output"][0], out)


def main():
    os.makedirs(HAM, exist_ok=True)
    n = sum(1 for i, k in enumerate(SPEC["klipler"], 1) if not os.path.exists(os.path.join(HAM, k.get("ad", f"klip-{i}") + ".mp4")))
    est = (0 if os.path.exists(os.path.join(HAM, "sunucu.jpg")) else 8) + n * 8 * 15 + (30 if SPEC.get("avatar") and not os.path.exists(os.path.join(HAM, "avatar.mp4")) else 0)
    cap = int(os.environ.get("MAX_CREDITS", "600"))
    start = balance()
    print(f"Bakiye {start}, tahmini {est}, tavan {cap}")
    if est > cap:
        sys.exit("Tahmini harcama tavanı aşıyor, durdum.")
    step("foto", foto)
    if os.path.exists(os.path.join(HAM, "sunucu.jpg")):
        step("klipler", klipler)
        step("avatar", avatar)
    end = balance()
    LOG.append({"bakiye_once": start, "bakiye_sonra": end, "zaman": time.strftime("%Y-%m-%d %H:%M")})
    p = os.path.join(HERE, "harcama.json")
    old = json.load(open(p)) if os.path.exists(p) else []
    json.dump(old + LOG, open(p, "w"), ensure_ascii=False, indent=1)
    print("Bakiye:", start, "->", end)


main()
