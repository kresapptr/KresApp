"""Günlük izleme: performans raporu, kötü giden reklamı duraklatma, e-posta."""
import datetime as dt, os, sys, traceback
from meta import AD_ACCOUNT, CAMPAIGN_NAME, TOKEN, get, post, get_all, MetaError
import mailer

MIN_DAYS = 3          # bu kadar gün dolmadan kimse kapatılmaz
MIN_IMPR = 1500       # karar için en az gösterim
MIN_CTR = 0.5         # % bağlantı tıklama oranı alt sınırı
lines = []


def say(s=""):
    print(s, flush=True)
    lines.append(s)


def lpv(row):
    for a in row.get("actions", []) or []:
        if a.get("action_type") == "landing_page_view":
            return int(float(a["value"]))
    return 0


TOKEN_WARN_DAYS = 7


def token_check():
    """Jetonun bitişine TOKEN_WARN_DAYS gün kala uyarı döndürür (yoksa None)."""
    try:
        d = get("debug_token", input_token=TOKEN).get("data", {})
    except MetaError as e:
        return f"Jeton durumu okunamadı: {e}"
    if not d.get("is_valid", True):
        return "Meta jetonu GEÇERSİZ. Reklamlar yönetilemiyor; yeni jeton gerekiyor."
    exp = d.get("expires_at") or 0
    if not exp:
        return None
    left = (dt.datetime.fromtimestamp(exp, dt.timezone.utc) - dt.datetime.now(dt.timezone.utc)).days
    if left <= TOKEN_WARN_DAYS:
        return f"Meta jetonunun süresi {left} gün içinde doluyor ({dt.datetime.fromtimestamp(exp):%d.%m.%Y}). Yenilemek gerekiyor."
    say(f"Jeton: {left} gün geçerli.")
    return None


def regs(row):
    """Pixel CompleteRegistration (14 gün deneme kaydı) sayısı."""
    for a in row.get("actions", []) or []:
        if a.get("action_type") in ("offsite_conversion.fb_pixel_complete_registration", "complete_registration"):
            return int(float(a["value"]))
    return 0


def main():
    camps = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status,lifetime_budget,start_time,stop_time")
             if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    if not camps:
        say("Kampanya bulunamadı.")
        return "Kampanya bulunamadı"
    camp = camps[0]
    adsets = get_all(f"{camp['id']}/adsets", fields="id,start_time,end_time,effective_status")
    start = dt.datetime.fromisoformat(adsets[0]["start_time"].replace("+0000", "+00:00")) if adsets else None
    now = dt.datetime.now(dt.timezone.utc)
    age = (now - start).days if start else 0
    ins = get(f"{camp['id']}/insights", level="ad", date_preset="maximum",
              fields="ad_id,ad_name,spend,impressions,reach,inline_link_clicks,inline_link_click_ctr,actions").get("data", [])
    by_ad = {r["ad_id"]: r for r in ins}
    ads = get_all(f"{camp['id']}/ads", fields="id,name,effective_status,ad_review_feedback")
    total_spend = sum(float(r.get("spend", 0)) for r in ins)
    total_lpv = sum(lpv(r) for r in ins)
    total_clicks = sum(int(r.get("inline_link_clicks", 0)) for r in ins)
    total_regs = sum(regs(r) for r in ins)
    budget = int(camp.get("lifetime_budget", 0)) / 100
    end = dt.datetime.fromisoformat(adsets[0]["end_time"].replace("+0000", "+00:00").replace("+0300", "+03:00")) if adsets and adsets[0].get("end_time") else None
    total_days = (end - start).days + 1 if (start and end) else 0
    say(f"Kampanya: {camp['name']} — durum {camp['effective_status']}, gün {age + 1}" + (f"/{total_days}" if total_days else ""))
    say(f"Harcanan: {total_spend:.2f} TL / {budget:.0f} TL")
    say(f"Bağlantı tıklaması: {total_clicks}, açılış sayfası görüntüleme: {total_lpv}"
        + (f", sayfa görüntüleme başı {total_spend / total_lpv:.2f} TL" if total_lpv else ""))
    say(f"Reklamdan gelen deneme kaydı: {total_regs}" + (f", kayıt başı {total_spend / total_regs:.2f} TL" if total_regs else "")
        + " (Meta'nın reklama bağladığı kayıtlar: tıklamadan sonra 7 gün, görüntülemeden sonra 1 gün)")
    site_regs = None
    try:
        site_regs, t0 = 0, int(start.timestamp()) if start else int(now.timestamp()) - 30 * 86400
        for row in get("1673143057494621/stats", aggregation="event", start_time=t0, end_time=int(now.timestamp())).get("data", []):
            site_regs += sum(int(d.get("count", 0)) for d in row.get("data", []) if d.get("value") == "CompleteRegistration")
        say(f"Sitedeki tüm deneme kayıtları (Pixel, kampanya başından beri): {site_regs}")
    except Exception as e:
        say(f"Sitedeki tüm deneme kayıtları okunamadı: {str(e)[:120]}")
    regs_seen = max(total_regs, site_regs or 0)
    conv = f"%{100 * regs_seen / total_lpv:.1f}" if total_lpv else "-"
    say(f"Ziyaret / kayıt: reklamdan {total_lpv} site ziyareti, {regs_seen} deneme kaydı (dönüşüm {conv})")
    if total_lpv >= 50 and regs_seen == 0:
        say(f"UYARI: {total_lpv} ziyarete rağmen hiç deneme kaydı yok. Form doldurulmuyor, kayıt akışını kontrol edin "
            "(Instagram uygulama içi tarayıcıda SMS doğrulaması ve form adımları).")
    elif total_lpv >= 100 and regs_seen / total_lpv < 0.005:
        say(f"UYARI: kayıt oranı çok düşük ({conv}). Form doldurulmuyor olabilir, kayıt akışını kontrol edin.")
    try:
        form_lines = form_raporu()
        for l in form_lines:
            say(l)
    except Exception as e:
        say(f"Anında form raporu okunamadı: {str(e)[:120]}")
    say()
    rows = []
    for ad in ads:
        r = by_ad.get(ad["id"], {})
        impr = int(r.get("impressions", 0))
        ctr = float(r.get("inline_link_click_ctr", 0) or 0)
        rows.append((ad, impr, ctr, float(r.get("spend", 0)), int(r.get("inline_link_clicks", 0)), lpv(r)))
        fb = ad.get("ad_review_feedback")
        say(f"• {ad['name']}: {ad['effective_status']} | {impr} gösterim | {r.get('inline_link_clicks', 0)} tıklama"
            f" | TO %{ctr:.2f} | {lpv(r)} sayfa görüntüleme | {regs(r)} kayıt | {float(r.get('spend', 0)):.2f} TL"
            + (f" | inceleme notu: {fb}" if fb else ""))
    say()
    active = [x for x in rows if x[0]["effective_status"] == "ACTIVE"]
    if age >= MIN_DAYS and len(active) > 1:
        good = [x for x in active if x[1] >= MIN_IMPR and x[2] >= MIN_CTR]
        for ad, impr, ctr, *_ in active:
            if impr >= MIN_IMPR and ctr < MIN_CTR and good and len(active) > 1:
                post(ad["id"], status="PAUSED")
                active = [x for x in active if x[0]["id"] != ad["id"]]
                say(f"DURAKLATILDI: {ad['name']} (TO %{ctr:.2f} < %{MIN_CTR}, {impr} gösterim). Bütçe diğer reklamlara kayar.")
    else:
        say(f"Karar kuralı {MIN_DAYS}. günden itibaren çalışır (TO %{MIN_CTR} altı ve en az {MIN_IMPR} gösterim).")
    if total_clicks >= 50 and total_lpv / max(total_clicks, 1) < 0.4:
        say("Uyarı: tıklayanların çoğu sayfa açılmadan çıkıyor (sayfa hızı/mobil görünüm kontrol edilmeli).")
    return f"gün {age + 1}, {total_spend:.0f} TL, {total_lpv} ziyaret, {total_regs} kayıt"



FORM_CAMP = "KresApp | Anında form | Aralık 26 (API)"
FORM_ID = "1176089431737259"
FORM_PAGE = "1506468325882247"


def form_raporu():
    out = []
    camps = [c for c in get_all("act_3043099432729872/campaigns", fields="id,name,effective_status") if c["name"] == FORM_CAMP]
    if not camps:
        return out
    c = camps[0]
    ins = get(f"{c['id']}/insights", date_preset="maximum", fields="spend,actions").get("data", [])
    spend = sum(float(r.get("spend", 0)) for r in ins)
    leads = sum(int(a.get("value", 0)) for r in ins for a in r.get("actions", []) if a.get("action_type") == "lead")
    out.append(f"Anında form reklamı ({c['effective_status']}): {spend:.2f} TL, {leads} form dolduran"
               + (f", kişi başı {spend / leads:.2f} TL" if leads else ""))
    try:
        import meta
        ptok = get(FORM_PAGE, fields="access_token").get("access_token")
        old, meta.TOKEN = meta.TOKEN, ptok
        try:
            since = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).timestamp())
            ls = get(f"{FORM_ID}/leads", fields="created_time,field_data",
                     filtering=[{"field": "time_created", "operator": "GREATER_THAN", "value": since}]).get("data", [])
        finally:
            meta.TOKEN = old
        out.append(f"Son 24 saatte formdan gelen kişiler: {len(ls)}")
        for l in ls:
            f = {d["name"]: ", ".join(d.get("values", [])) for d in l.get("field_data", [])}
            out.append(f"  - {f.get('full_name', '?')} | {f.get('phone_number', '?')} | {f.get('kurum_adi', '?')} | {l.get('created_time', '')[:16]}")
    except Exception as e:
        out.append(f"Form kişileri okunamadı (jetona leads_retrieval izni gerekli): {str(e)[:100]}")
    return out

if __name__ == "__main__":
    try:
        warn = token_check()
        if warn:
            say(f"UYARI: {warn}")
        summary = main()
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "instagram", "yayin"))
            from ozet import instagram_bolumu
            for l in instagram_bolumu():
                say(l)
        except Exception as e:
            say(f"Instagram bölümü hazırlanamadı: {str(e)[:120]}")
        subject = f"KresApp reklam raporu: {summary}"
        if warn:
            subject = "JETON UYARISI | " + subject
        mailer.send(subject, "\n".join(lines))
    except Exception as e:
        traceback.print_exc()
        mailer.send("KresApp reklam: izleme HATASI", "\n".join(lines) + f"\n\nHata: {e}")
        sys.exit(1)
