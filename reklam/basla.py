"""9 Aralık (Mustafa onayı): reklamlar kres.app/basla/ sayfasına gider, ana set müdür/kurucuya daraltılır.
1) Canlı sayfayı doğrular (form ilk ekranda); yoksa hiçbir şeye dokunmaz.
2) Ana kampanyadaki her reklamın kreatifini aynı içerikle, yalnızca linki değiştirerek yeniden kurar.
3) Ana setten veli (aile durumu), genel öğretmen/asistan meslekleri ve geniş Eğitim sektörü çıkarılır.
KURU=1 ile yalnızca ne yapılacağını yazar. Kişisel veri yazmaz."""
import copy, json, os, re, sys, traceback, urllib.request
from meta import AD_ACCOUNT, CAMPAIGN_NAME, get, post, get_all, MetaError
import mailer

KURU = os.environ.get("KURU") == "1"
NEW = "https://kres.app/basla/?utm_source=instagram&utm_medium=paid_social&utm_campaign=deneme_14gun_aralik26&utm_content={}"
DROP_WORK = {"123848137751615", "114932838522554", "1595631600680239"}  # Öğretmen, Assistant teacher, Preschool Assistant
MAIN_PREFIX = "Anaokulu ve kreş: yönetici"
MAIN_NAME = "Anaokulu ve kreş: yönetici ve kurucu | TR 25-55 | IG"
log = []


def say(s):
    print(s, flush=True); log.append(s)


def check_page():
    def fetch(u):
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (iPhone) KresApp-check"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    st, html = fetch("https://kres.app/basla/?utm_source=kontrol")
    ok = st == 200 and 'id="signupForm"' in html and "basla.js" in html
    m = re.search(r'src="(/basla/basla\.js[^"]*)"', html)
    js_ok = False
    if m:
        st2, js = fetch("https://kres.app" + m.group(1))
        js_ok = st2 == 200 and "create-demo" in js
    pc_st, _ = fetch("https://kres.app/api/public-config")
    say(f"Sayfa kontrolü: /basla/ {st}, form {'var' if ok else 'YOK'}, basla.js {'çalışıyor' if js_ok else 'YOK'}, public-config {pc_st}")
    if not (ok and js_ok):
        raise SystemExit("kres.app/basla canlıda değil; reklamlara dokunulmadı.")


def relink(obj, url):
    """Kreatif içindeki tüm kres.app linklerini yeni linkle değiştirir."""
    if isinstance(obj, dict):
        return {k: (url if isinstance(v, str) and "kres.app" in v and k in ("link", "website_url") else relink(v, url)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [relink(x, url) for x in obj]
    return obj


def clean_oss(oss):
    oss = copy.deepcopy(oss)
    for key in ("video_data", "link_data"):
        d = oss.get(key)
        if d:
            if d.get("image_hash"):
                d.pop("image_url", None)
            d.pop("picture", None) if d.get("image_hash") else None
    return oss


def clean_afs(afs):
    afs = copy.deepcopy(afs)
    for k in ("optimization_type", "additional_data", "reasons_to_shop", "shops_bundle"):
        afs.pop(k, None)
    for v in afs.get("videos", []):
        for k in ("url", "thumbnail_url", "url_tags"):
            v.pop(k, None)
    for i in afs.get("images", []):
        if i.get("hash"):
            i.pop("url", None)
    return afs


def main():
    check_page()
    camp = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
            if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")][0]
    ads = get_all(f"{camp['id']}/ads", fields="id,name,status,effective_status,creative{id}")
    done, moved, skipped = {}, 0, 0
    for a in ads:
        if a["status"] != "ACTIVE" or a["effective_status"] in ("DELETED", "ARCHIVED", "ADSET_PAUSED", "CAMPAIGN_PAUSED"):
            continue  # duraklatılmış eski reklamlar olduğu gibi kalır
        base = a["name"].split(" | ")[0]
        url = NEW.format(base)
        old = a["creative"]["id"]
        if old not in done:
            c = get(old, fields="name,object_story_spec,asset_feed_spec,url_tags")
            blob = json.dumps(c)
            if "kres.app/basla" in blob:
                done[old] = None
            elif "kres.app" not in blob:
                say(f"{a['name']}: kreatifte link bulunamadı, atlandı"); skipped += 1; done[old] = None
            else:
                kw = {"name": (c.get("name") or base) + " | basla",
                      "object_story_spec": relink(clean_oss(c.get("object_story_spec", {})), url)}
                if c.get("asset_feed_spec"):
                    kw["asset_feed_spec"] = relink(clean_afs(c["asset_feed_spec"]), url)
                if KURU:
                    say(f"[KURU] {a['name']}: yeni kreatif kurulacak (alanlar: {sorted(kw)})"); done[old] = None
                else:
                    try:
                        done[old] = post(f"{AD_ACCOUNT}/adcreatives", **kw)["id"]
                    except MetaError as e:
                        say(f"{a['name']}: yeni kreatif kurulamadı: {e}"); skipped += 1; done[old] = None
        new = done[old]
        if new:
            try:
                post(a["id"], creative={"creative_id": new})
                moved += 1
                say(f"{a['name']} ({a['effective_status']}): link kres.app/basla'ya çevrildi")
            except MetaError as e:
                say(f"{a['name']}: güncellenemedi: {e}"); skipped += 1
    say(f"Reklam linkleri: {moved} reklam çevrildi, {skipped} reklam sorunlu.")

    sets = get_all(f"{camp['id']}/adsets", fields="id,name,targeting,effective_status")
    ms = [s for s in sets if s["name"].startswith(MAIN_PREFIX)][0]
    try:
        before = get(f"{ms['id']}/delivery_estimate", optimization_goal="LANDING_PAGE_VIEWS")["data"][0].get("estimate_mau_upper_bound")
    except Exception:
        before = "?"
    t = ms["targeting"]
    spec = dict((t.get("flexible_spec") or [{}])[0])
    spec.pop("family_statuses", None)
    spec.pop("industries", None)
    spec["work_positions"] = [w for w in spec.get("work_positions", []) if w["id"] not in DROP_WORK]
    t["flexible_spec"] = [{k: v for k, v in spec.items() if v}]
    t["age_min"], t["age_max"] = 25, 55
    say("Ana set yeni hedef (VEYA): ilgi " + ", ".join(i["name"] for i in spec.get("interests", []))
        + " | meslek " + ", ".join(w["name"] for w in spec.get("work_positions", [])) + " | 25-55 yaş")
    if not KURU:
        post(ms["id"], targeting=json.dumps(t), name=MAIN_NAME)
        try:
            after = get(f"{ms['id']}/delivery_estimate", optimization_goal="LANDING_PAGE_VIEWS")["data"][0].get("estimate_mau_upper_bound")
        except Exception:
            after = "?"
        say(f"Ana set daraltıldı: veli, genel öğretmen ve geniş Eğitim sektörü çıkarıldı. Tahmini kitle üst sınırı {before} → {after}")


try:
    main()
    if not KURU:
        mailer.send("KresApp reklam: linkler kres.app/basla'ya çevrildi, kitle daraltıldı", "\n".join(log))
except SystemExit:
    mailer.send("KresApp reklam HATA: kres.app/basla canlıda görünmüyor", "\n".join(log))
    raise
except Exception as e:
    traceback.print_exc()
    mailer.send("KresApp reklam HATA: link çevirme", "\n".join(log) + f"\n\nHata: {e}")
    sys.exit(1)
