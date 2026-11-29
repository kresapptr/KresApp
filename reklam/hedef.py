"""Hedef kitle (Mustafa, 29 Kasım): anaokulu ve kreş yöneticileri, çalışanları (öğretmenler),
okul öncesi çocuğu olan veliler ve anaokulu/kreş sayfalarını yönetenler.
Bütçe kampanya düzeyinde (1000 TL toplam), reklam seti eklemek bütçeyi değiştirmez.
1) Ana set: ilgi alanı VEYA meslek VEYA sektör VEYA veli durumu (geniş VEYA listesi).
2) "Sayfa yöneticileri" seti: işletme/IG business sayfası yöneticisi VE anaokulu/kreş ilgisi.
   Ana setteki sunuculu reklamlar aynı kreatifle bu sete de kopyalanır."""
import json
from meta import AD_ACCOUNT, CAMPAIGN_NAME, get, post, get_all, MetaError
import mailer

BAD = {"6003727806960", "6003305263476", "6003737012891", "6015899862035"}  # ilk denemede gelen alakasız sonuçlar
WRONG_NAMES = ("kötü öğretmen", "weareteachers", "parenting (dergi)", "motherhood in-style", "positive parenting")
EXTRA_INTERESTS = [("6003306206853", "Erken çocukluk eğitimi"), ("6003106276829", "Kreş"),
                   ("6003359693804", "kreş"), ("6003225250345", "anaokulu"), ("6769952293700", "İlk ve orta öğretim")]
CORE_INTERESTS = [("6003306206853", "Erken çocukluk eğitimi"), ("6003106276829", "Kreş"),
                  ("6003359693804", "kreş"), ("6003225250345", "anaokulu")]
FAMILY = [("6023005372383", "Ebeveynler (12 aya kadar)"), ("6023005458383", "1-2 yaş çocuğu olan anne babalar"),
          ("6023005529383", "Anaokulu çağında çocuğu olan anne babalar (3-5)")]
WORK = [("123848137751615", "Öğretmen"), ("109398559087414", "Preschool teacher"),
        ("1559104057693301", "Preschool Director"), ("1595631600680239", "Preschool Assistant"),
        ("114932838522554", "Assistant teacher")]
INDUSTRY = [("6008888998983", "Eğitim ve Kütüphaneler")]
ADMINS = [("6020530281783", "İşletme sayfası yöneticileri"), ("6297846662583", "Instagram Business Profili Yöneticileri"),
          ("6020530280983", "Topluluk ve Kulüp sayfası yöneticileri")]
MAIN_NAME = "Anaokulu ve kreş: yönetici, çalışan, veli | TR 22-55 | IG"
PAGE_NAME = "Anaokulu ve kreş sayfa yöneticileri | TR 22-55 | IG"
SUFFIX = " | sayfa"
log = []


def say(s):
    print(s, flush=True); log.append(s)


def ids(lst):
    return [{"id": i, "name": n} for i, n in lst]


def safe_post(path, t, **kw):
    for attempt in range(3):
        try:
            return post(path, targeting=json.dumps(t), **kw)
        except MetaError as e:
            import re
            dead = set(re.findall(r'"deprecated_interest_id":"(\d+)"', str(e)))
            if not dead or attempt == 2:
                raise
            for spec in t["flexible_spec"]:
                if "interests" in spec:
                    spec["interests"] = [i for i in spec["interests"] if i["id"] not in dead]
            say(f"Meta'nın kaldırdığı ilgi alanları çıkarıldı: {dead}")


def estimate(adset_id):
    try:
        est = get(f"{adset_id}/delivery_estimate", optimization_goal="LANDING_PAGE_VIEWS").get("data", [{}])[0]
        return f"{est.get('estimate_mau_lower_bound','?')} – {est.get('estimate_mau_upper_bound','?')}"
    except MetaError as e:
        return f"alınamadı ({e})"


def main():
    camp = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
            if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")][0]
    fields = "id,name,targeting,start_time,end_time,billing_event,optimization_goal,destination_type,promoted_object,status"
    adsets = get_all(f"{camp['id']}/adsets", fields=fields)
    main_set = [a for a in adsets if a["name"] != PAGE_NAME][0]
    t = main_set["targeting"]
    spec = dict((t.get("flexible_spec") or [{}])[0])
    ints = [i for i in spec.get("interests", []) if i["id"] not in BAD and not i["name"].lower().startswith(WRONG_NAMES)]
    have = {i["id"] for i in ints}
    ints += [i for i in ids(EXTRA_INTERESTS) if i["id"] not in have]
    t["flexible_spec"] = [{"interests": ints, "family_statuses": ids(FAMILY), "work_positions": ids(WORK),
                           "industries": ids(INDUSTRY)}]
    t["age_min"], t["age_max"] = 22, 55
    safe_post(main_set["id"], t, name=MAIN_NAME)
    say(f"1) {MAIN_NAME} ({main_set['id']}) güncellendi. VEYA ile:")
    say("   ilgi: " + ", ".join(i["name"] for i in ints))
    say("   veli: " + ", ".join(n for _, n in FAMILY))
    say("   meslek: " + ", ".join(n for _, n in WORK) + "; sektör: Eğitim ve Kütüphaneler")
    say(f"   tahmini kitle: {estimate(main_set['id'])}")

    page = [a for a in adsets if a["name"] == PAGE_NAME]
    t2 = json.loads(json.dumps(t))
    t2["flexible_spec"] = [{"behaviors": ids(ADMINS)}, {"interests": ids(CORE_INTERESTS) + [i for i in ints if i["id"] not in {x for x, _ in CORE_INTERESTS} and "eğitim" in i["name"].lower()]}]
    if page:
        pid = page[0]["id"]; safe_post(pid, t2, name=PAGE_NAME)
    else:
        kw = dict(name=PAGE_NAME, campaign_id=camp["id"], billing_event=main_set["billing_event"],
                  optimization_goal=main_set["optimization_goal"], destination_type=main_set.get("destination_type", "WEBSITE"),
                  status="ACTIVE", start_time=main_set["start_time"], end_time=main_set["end_time"])
        if main_set.get("promoted_object"):
            kw["promoted_object"] = json.dumps(main_set["promoted_object"])
        pid = safe_post(f"{AD_ACCOUNT}/adsets", t2, **kw)["id"]
    say(f"2) {PAGE_NAME} ({pid}): (işletme sayfası YA DA Instagram işletme profili yöneticisi) VE (anaokulu/kreş/erken çocukluk ilgisi).")
    say(f"   tahmini kitle: {estimate(pid)}")
    existing = {a["name"] for a in get_all(f"{pid}/ads", fields="name,effective_status") if a["effective_status"] not in ("DELETED", "ARCHIVED")}
    for a in get_all(f"{main_set['id']}/ads", fields="id,name,status,effective_status,creative{id}"):
        if "sunucu" not in a["name"] or a["effective_status"] in ("DELETED", "ARCHIVED", "DISAPPROVED"):
            continue
        n = a["name"] + SUFFIX
        if n in existing:
            continue
        new = post(f"{AD_ACCOUNT}/ads", name=n, adset_id=pid, creative={"creative_id": a["creative"]["id"]}, status=a["status"])["id"]
        say(f"   reklam kopyalandı: {n} ({new}, {a['status']})")
    say("Toplam bütçe kampanya düzeyinde 1000 TL, değişmedi; Meta iki set arasında kendisi dağıtır.")
    say("Not: Meta belirli bir işletme türünün (yalnızca anaokulu/kreş) sayfalarını yönetenleri doğrudan seçtirmiyor; en yakın yol sayfa yöneticisi VE anaokulu/kreş ilgisi kesişimi.")


try:
    main()
    mailer.send("KresApp reklam: hedef kitle genişletildi", "\n".join(log))
except Exception as e:
    mailer.send("KresApp reklam: hedef kitle güncelleme HATASI", "\n".join(log) + f"\n\nHata: {e}")
    raise
