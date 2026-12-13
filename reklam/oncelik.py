"""Öncelik: gerçekçi sunuculu videolar (adında "sunucu" geçen reklamlar).

En az bir sunuculu reklam yayındaysa (ACTIVE, yani Meta onayından geçmiş),
kampanyadaki diğer aktif reklamları duraklatır. Böylece aynı reklam setinin
bütçesi tamamen sunuculu videolara gider; toplam bütçe değişmez.
Hiçbir sunuculu reklam yayında değilse hiçbir şeye dokunmaz (yayın durmasın).
Değişiklik olursa e-posta atar, yoksa sessiz kalır.
"""
import sys
from meta import AD_ACCOUNT, CAMPAIGN_NAME, post, get_all
import mailer

KEYS = ("sunucu", "servis", "banka")  # 11 Aralık: servis; 13 Aralık: banka eşleşmesi reklamı

def oncelikli(name):
    return any(k in name for k in KEYS)
# eski reklam -> yerine geçen; yenisi yayına girince eskisi duraklatılır
# 29 Kasım: "anaokulu ve kreş" düzeltmesi; eski metinli sunuculu reklamlar düzeltilmişi yayına girince durur
REPLACED = {"E-video-sunucu": "E3-video-sunucu", "E2-video-sunucu": "E3-video-sunucu",
            "F-video-sunucu-2": "F2-video-sunucu-2", "G-video-sunucu-3": "G2-video-sunucu-3",
            # 13 Aralık: zayıf aidat reklamının yerine banka eşleşmesi videosu
            "H-video-sunucu-aidat": "K-video-banka-aidat"}


def base(n):
    return n.split(" | ")[0]


def main():
    camps = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
             if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    if not camps:
        sys.exit("Kampanya bulunamadı")
    ads = get_all(f"{camps[0]['id']}/ads", fields="id,name,status,effective_status")
    live = [a for a in ads if oncelikli(a["name"]) and a["effective_status"] == "ACTIVE" and REPLACED.get(base(a["name"])) not in {base(b["name"]) for b in ads if b["effective_status"] == "ACTIVE"}]
    print("Sunuculu yayında:", [a["name"] for a in live])
    for a in ads:
        print(f"  {a['name']}: {a['status']}/{a['effective_status']}")
    if not live:
        print("Henüz yayında sunuculu reklam yok, dokunulmadı.")
        return
    paused = []
    live_names = {base(a["name"]) for a in live}
    for a in ads:
        if REPLACED.get(base(a["name"])) in live_names and a["status"] == "ACTIVE":
            post(a["id"], status="PAUSED")
            paused.append(a["name"] + " (yerine " + REPLACED[base(a["name"])] + " geçti)")
            continue
        if not oncelikli(a["name"]) and a["status"] == "ACTIVE":
            post(a["id"], status="PAUSED")
            paused.append(a["name"])
    if paused:
        body = ("Gerçekçi sunuculu videolar öncelikli olsun diye kampanyadaki diğer reklamlar duraklatıldı:\n- "
                + "\n- ".join(paused)
                + "\n\nYayındaki sunuculu reklamlar:\n- " + "\n- ".join(a["name"] for a in live)
                + "\n\nToplam bütçe değişmedi; aynı reklam setinin bütçesi artık sunuculu videolara gidiyor.")
        print(body)
        mailer.send("KresApp reklam: öncelik sunuculu videolarda", body)


main()
