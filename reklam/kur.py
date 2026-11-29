"""Kampanyayı Meta Marketing API ile kurar. Önce her şey PAUSED kurulur;
AKTIFLESTIR=1 ise sonunda yayına alınır. Sonuç e-postayla bildirilir."""
import re, base64, datetime as dt, os, sys, pathlib, traceback
from meta import AD_ACCOUNT, BUSINESS_ID, IG_USER_ID, CAMPAIGN_NAME, get, post, get_all, MetaError
import mailer

ROOT = pathlib.Path(__file__).resolve().parent.parent / "instagram" / "reklam-01"
BUDGET_TL = 1000
DAYS = 14
UTM = "https://kres.app/?utm_source=instagram&utm_medium=paid_social&utm_campaign=deneme_14gun_aralik26&utm_content={}#signup"
TITLE = "14 gün ücretsiz deneyin"
DESC = "Kredi kartı gerekmez."
ADS = [
    ("A-tek-uygulama", "A",
     "Yoklama, aidat, günlük rapor, veli mesajları ve duyurular tek uygulamada. Kâğıt, Excel ve WhatsApp grupları arasında kaybolmayın.\n\nKurumlar için 14 gün ücretsiz, kredi kartı gerekmez. Hesabınızı açın, panele hemen girin."),
    ("B-dekont", "B",
     "Dekont toplamak yok. Veli aidatı havale, EFT ya da FAST ile öder; KresApp hareketi bankadan çeker ve doğru öğrencinin taksitiyle eşleştirir. Vadesi yaklaşan aidat için hatırlatma veliye kendiliğinden gider.\n\nKurumlar için 14 gün ücretsiz, kredi kartı gerekmez."),
    ("C-numara", "C",
     "Öğretmenleriniz kişisel numaralarını velilere vermek zorunda kalmasın. Veli öğretmeni KresApp sohbetinden tek dokunuşla sesli ya da görüntülü arar; kimin kimi arayabileceğini kurumdaki roller belirler.\n\nKurumlar için 14 gün ücretsiz, kredi kartı gerekmez."),
]
INTEREST_QUERIES = ["Okul öncesi eğitim", "Anaokulu", "Kreş", "Erken çocukluk eğitimi",
                    "Montessori", "Çocuk gelişimi", "Eğitim yönetimi", "Preschool",
                    "Kindergarten", "Early childhood education", "Child care"]
log = []


def say(s):
    print(s, flush=True)
    log.append(s)


def find_page():
    for path in (f"{BUSINESS_ID}/owned_pages", f"{AD_ACCOUNT}/promote_pages", "me/accounts"):
        try:
            pages = get_all(path, fields="id,name")
        except MetaError as e:
            say(f"Sayfa arama ({path}) hata: {e}")
            continue
        if pages:
            say(f"Facebook sayfası: {pages[0]['name']} ({pages[0]['id']})")
            return pages[0]["id"]
    return None


def interests():
    found, seen = [], set()
    for q in INTEREST_QUERIES:
        try:
            res = get("search", type="adinterest", q=q, locale="tr_TR", limit=3).get("data", [])
        except MetaError as e:
            say(f"İlgi alanı '{q}' aranamadı: {e}")
            continue
        for r in res[:1]:
            if (r.get("audience_size_upper_bound") or 0) > 200_000_000:
                say(f"İlgi alanı atlandı (çok geniş): '{q}' -> {r['name']}")
                continue
            if r["id"] not in seen:
                seen.add(r["id"])
                found.append({"id": r["id"], "name": r["name"]})
                say(f"İlgi alanı: '{q}' -> {r['name']} (~{r.get('audience_size_lower_bound','?')}-{r.get('audience_size_upper_bound','?')})")
    return found


def turkish_locale():
    try:
        for r in get("search", type="adlocale", q="Turkish").get("data", []):
            if "Turkish" in r.get("name", ""):
                return [r["key"]]
    except MetaError as e:
        say(f"Dil aranamadı: {e}")
    return None


def upload(name):
    data = base64.b64encode((ROOT / name).read_bytes()).decode()
    res = post(f"{AD_ACCOUNT}/adimages", bytes=data)
    h = list(res["images"].values())[0]["hash"]
    say(f"Görsel yüklendi: {name}")
    return h


def creative(name, letter, body, page_id):
    feed, story = upload(f"kresapp-reklam-{letter}-feed.jpg"), upload(f"kresapp-reklam-{letter}-story.jpg")
    link = UTM.format(name)
    oss = {"instagram_user_id": IG_USER_ID}
    if page_id:
        oss["page_id"] = page_id
    afs = {
        "images": [{"hash": feed, "adlabels": [{"name": f"{letter}feed"}]},
                   {"hash": story, "adlabels": [{"name": f"{letter}story"}]}],
        "bodies": [{"text": body}], "titles": [{"text": TITLE}], "descriptions": [{"text": DESC}],
        "link_urls": [{"website_url": link}], "call_to_action_types": ["SIGN_UP"],
        "ad_formats": ["SINGLE_IMAGE"],
        "asset_customization_rules": [
            {"customization_spec": {"publisher_platforms": ["instagram"],
                                    "instagram_positions": ["stream", "explore", "explore_home", "profile_feed"]},
             "image_label": {"name": f"{letter}feed"}, "priority": 1},
            {"customization_spec": {"publisher_platforms": ["instagram"],
                                    "instagram_positions": ["story", "reels"]},
             "image_label": {"name": f"{letter}story"}, "priority": 2},
        ],
    }
    try:
        cid = post(f"{AD_ACCOUNT}/adcreatives", name=f"{name} kreatif", object_story_spec=oss, asset_feed_spec=afs)["id"]
        say(f"Kreatif {name}: akış 4:5 + hikâye 9:16")
        return cid
    except MetaError as e:
        say(f"Yerleşime göre görsel kurulamadı ({e}); tek görselle deneniyor.")
    oss["link_data"] = {"image_hash": feed, "link": link, "message": body, "name": TITLE,
                        "description": DESC, "call_to_action": {"type": "SIGN_UP", "value": {"link": link}}}
    cid = post(f"{AD_ACCOUNT}/adcreatives", name=f"{name} kreatif", object_story_spec=oss)["id"]
    say(f"Kreatif {name}: tek görsel (4:5)")
    return cid


def main():
    activate = os.environ.get("AKTIFLESTIR") == "1"
    for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status"):
        if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED"):
            if not get_all(f"{c['id']}/adsets", fields="id"):
                post(c["id"], status="DELETED")
                say(f"Yarım kalan boş kampanya silindi: {c['id']}")
                continue
            raise SystemExit(f"Kampanya zaten var: {c['id']} ({c['effective_status']}). Yeniden kurulmadı.")
    page_id = find_page()
    if not page_id:
        say("Facebook Sayfası yok; yalnızca Instagram hesabıyla (kres.app) kreatif deneniyor.")
    # Kreatifler kampanyadan ÖNCE kurulur: biri kurulamazsa yarım kampanya kalmaz.
    creatives = [(name, creative(name, letter, body, page_id)) for name, letter, body in ADS]
    ints = interests()
    if not ints:
        raise MetaError("Hiç ilgi alanı bulunamadı.")
    camp = post(f"{AD_ACCOUNT}/campaigns", name=CAMPAIGN_NAME, objective="OUTCOME_TRAFFIC",
                special_ad_categories=[], status="PAUSED", buying_type="AUCTION",
                lifetime_budget=BUDGET_TL * 100, bid_strategy="LOWEST_COST_WITHOUT_CAP")["id"]
    say(f"Kampanya oluşturuldu: {camp} (toplam {BUDGET_TL} TL)")
    start = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15)
    end = start + dt.timedelta(days=DAYS)
    targeting = {
        "geo_locations": {"countries": ["TR"], "location_types": ["home", "recent"]},
        "age_min": 25, "age_max": 55,
        "flexible_spec": [{"interests": ints}],
        "publisher_platforms": ["instagram"],
        "instagram_positions": ["stream", "story", "reels", "profile_feed"],
        "targeting_automation": {"advantage_audience": 0},
    }
    loc = turkish_locale()
    if loc:
        targeting["locales"] = loc
    for attempt in range(3):
        try:
            adset = post(f"{AD_ACCOUNT}/adsets", name="Anaokulu ve kreş yöneticileri | TR 25-55 | IG",
                         campaign_id=camp, billing_event="IMPRESSIONS", optimization_goal="LANDING_PAGE_VIEWS",
                         destination_type="WEBSITE", targeting=targeting, status="PAUSED",
                         start_time=start.isoformat(), end_time=end.isoformat())["id"]
            break
        except MetaError as e:
            dead = set(re.findall(r'"deprecated_interest_id":"(\d+)"', str(e)))
            if not dead or attempt == 2:
                raise
            ints = [i for i in ints if i["id"] not in dead]
            if not ints:
                raise
            targeting["flexible_spec"] = [{"interests": ints}]
            say(f"Meta'nın kaldırdığı ilgi alanları çıkarıldı: {', '.join(sorted(dead))}")
    say(f"Reklam seti: {adset} ({start:%d.%m %H:%M} UTC – {end:%d.%m %H:%M} UTC)")
    try:
        est = get(f"{adset}/delivery_estimate", optimization_goal="LANDING_PAGE_VIEWS").get("data", [{}])[0]
        say(f"Tahmini kitle: {est.get('estimate_mau_lower_bound','?')} – {est.get('estimate_mau_upper_bound','?')} kişi")
    except MetaError as e:
        say(f"Kitle tahmini alınamadı: {e}")
    ads = []
    for name, cid in creatives:
        ads.append(post(f"{AD_ACCOUNT}/ads", name=name, adset_id=adset, creative={"creative_id": cid}, status="PAUSED")["id"])
        say(f"Reklam {name}: {ads[-1]}")
    if activate:
        for oid in ads + [adset, camp]:
            post(oid, status="ACTIVE")
        say("Kampanya, reklam seti ve 3 reklam AKTİF edildi. Meta incelemesinden sonra gösterim başlar.")
    else:
        say("Her şey DURAKLATILMIŞ kuruldu (AKTIFLESTIR=1 değil).")
    for a in get_all(f"{AD_ACCOUNT}/ads", fields="name,effective_status", filtering=[{"field": "campaign.id", "operator": "EQUAL", "value": camp}]):
        say(f"Durum {a['name']}: {a['effective_status']}")
    return camp


if __name__ == "__main__":
    try:
        main()
        mailer.send("KresApp reklam: kampanya kuruldu", "\n".join(log) + "\n\nReklam Yöneticisi: https://adsmanager.facebook.com/adsmanager/manage/campaigns?act=3043099432729872")
    except Exception as e:
        traceback.print_exc()
        mailer.send("KresApp reklam: kurulum HATASI", "\n".join(log) + f"\n\nHata: {e}")
        sys.exit(1)
