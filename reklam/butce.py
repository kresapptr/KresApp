"""Kampanyanın toplam bütçesini ve bitiş tarihini günceller (Mustafa, 7 Aralık: 3000 TL).

Bütçe kampanya düzeyinde (CBO, lifetime_budget); bitiş tarihi reklam setlerinde (end_time).
Toplam bütçe ve bitiş tarihi env ile verilir. Önce durumu yazar, sonra uygular, e-posta atar.
"""
import os, sys, datetime as dt
from meta import AD_ACCOUNT, CAMPAIGN_NAME, get, post, get_all
import mailer

BUDGET_TL = int(os.environ.get("TOPLAM_BUTCE_TL") or 0)
KALAN_TL = int(os.environ.get("KALAN_TL") or 0)  # verilirse: toplam = harcanan + kalan
END = os.environ["BITIS"]  # ör. 2026-12-31T23:59:00+0300


def main():
    camps = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status,lifetime_budget,stop_time")
             if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    if not camps:
        sys.exit("Kampanya bulunamadı")
    c = camps[0]
    ins = get(f"{c['id']}/insights", fields="spend,impressions,reach,clicks", date_preset="maximum").get("data", [{}])
    spend = float((ins or [{}])[0].get("spend", 0))
    old = int(c.get("lifetime_budget", 0)) / 100
    print(f"Kampanya {c['id']} {c['effective_status']}: bütçe {old:.0f} TL, harcanan {spend:.2f} TL")
    global BUDGET_TL
    if KALAN_TL:
        BUDGET_TL = int(spend + KALAN_TL + 0.999)
        print(f"Kalan {KALAN_TL} TL isteniyor: yeni toplam {BUDGET_TL} TL")
    if BUDGET_TL * 100 < spend * 100:
        sys.exit("Yeni bütçe harcanandan az olamaz")
    adsets = [a for a in get_all(f"{c['id']}/adsets", fields="id,name,effective_status,end_time")
              if a["effective_status"] not in ("DELETED", "ARCHIVED")]
    for a in adsets:
        print(f"  set {a['name']}: {a['effective_status']}, bitiş {a.get('end_time')}")
    for key in filter(None, os.environ.get("DURAKLAT_SET", "").split(",")):
        for a in adsets:
            if key.strip() in a["name"] and a["effective_status"] == "ACTIVE":
                post(a["id"], status="PAUSED")
                print("Set duraklatıldı:", a["name"])
    # önce bütçe (set bitişi uzayınca Meta daha yüksek asgari bütçe ister), sonra bitiş
    post(c["id"], lifetime_budget=BUDGET_TL * 100)
    for a in adsets:
        post(a["id"], end_time=END)
    c2 = get(c["id"], fields="lifetime_budget,effective_status")
    sets2 = [(a["name"], get(a["id"], fields="end_time")["end_time"]) for a in adsets]
    new = int(c2["lifetime_budget"]) / 100
    print(f"Yeni bütçe {new:.0f} TL; bitiş: {sets2}")
    end_d = dt.datetime.strptime(END[:10], "%Y-%m-%d").date()
    days = max(1, (end_d - dt.date.today()).days + 1)
    body = (f"Kampanya toplam bütçesi {old:.0f} TL'den {new:.0f} TL'ye güncellendi.\n"
            f"Şimdiye kadar harcanan: {spend:.2f} TL. Kalan {new - spend:.0f} TL, yaklaşık {days} günde "
            f"(günde ~{(new - spend) / days:.0f} TL) harcanacak.\n"
            f"Yeni bitiş: {END[:10]}.\nReklam setleri:\n- " + "\n- ".join(f"{n}: {e}" for n, e in sets2))
    print(body)
    mailer.send(f"KresApp reklam: bütçe {new:.0f} TL", body)


main()
