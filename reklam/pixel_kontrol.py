"""Salt okunur: canlı sitede CompleteRegistration kodu var mı, Pixel'e hangi olaylar geliyor."""
import json, re, time, urllib.request
from meta import get
PIXEL = "1673143057494621"
def fetch(u):
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 kresapp-bot"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
html = fetch("https://kres.app/")
print("index: fbq init", "fbq('init','%s')" % PIXEL in html, "| kresTrack tanımlı", "window.kresTrack" in html)
for m in sorted(set(re.findall(r'(script\.js\?v=[\w.]+|i18n\.js\?v=[\w.]+)', html))): print("dosya:", m)
sv = re.search(r'script\.js\?v=[\w.]+', html)
js = fetch("https://kres.app/" + (sv.group(0) if sv else "script.js"))
print("script.js: CompleteRegistration çağrısı", "CompleteRegistration" in js, "| create-demo", "create-demo" in js)
try:
    b = fetch("https://kres.app/basla/")
    bv = re.search(r'basla\.js\?v=[\w.]+', b)
    print("basla: sayfa", len(b), "bayt | js", bv.group(0) if bv else None)
    bj = fetch("https://kres.app/basla/" + (bv.group(0) if bv else "basla.js"))
    print("basla.js:", len(bj), "bayt | partial-lead", "partial-lead" in bj, "| FormStart", "FormStart" in bj)
except Exception as e:
    print("basla HATA", str(e)[:200])
now = int(time.time())
for agg in ("event", "url_by_rule", "browser_type", "device_type"):
    try:
        r = get(f"{PIXEL}/stats", aggregation=agg, start_time=now - 30 * 86400, end_time=now)
        tot = {}
        for row in r.get("data", []):
            for d in row.get("data", []):
                tot[d.get("value")] = tot.get(d.get("value"), 0) + int(d.get("count", 0))
        print(agg, json.dumps(dict(sorted(tot.items(), key=lambda x: -x[1])[:15]), ensure_ascii=False))
    except Exception as e:
        print(agg, "HATA", str(e)[:200])
try:
    r = get(f"{PIXEL}/stats", aggregation="event", start_time=now - 30 * 86400, end_time=now)
    for row in r.get("data", []):
        evs = {d["value"]: d["count"] for d in row.get("data", [])}
        if any(k != "PageView" for k in evs): print("gün", row.get("start_time"), evs)
except Exception as e: print("HATA", e)
print("pixel:", json.dumps(get(PIXEL, fields="name,last_fired_time,is_unavailable,data_use_setting,automatic_matching_fields,first_party_cookie_status"), ensure_ascii=False))
try:
    r = get(f"{PIXEL}/stats", aggregation="event", start_time=now - 2 * 86400, end_time=now)
    for row in r.get("data", []):
        print("saat", row.get("start_time"), {d["value"]: d["count"] for d in row.get("data", [])})
except Exception as e: print("HATA", e)
