"""Anında form (potansiyel müşteri) reklamı. Her şeyi DURAKLATILMIŞ kurar;
AKTIFLESTIR=1 verilirse kampanyayı açar. Bütçe: FORM_BUTCE_TL (toplam), bitiş BITIS."""
import datetime as dt, os
import mailer
from meta import get, post, get_all, MetaError, AD_ACCOUNT, IG_USER_ID, CAMPAIGN_NAME

PAGE_ID = "1506468325882247"
FORM_ID = "1176089431737259"
CAMP = "KresApp | Anında form | Aralık 26 (API)"
MAIN_ADSET = "120250464046690320"
KAYNAK = ["F2-video-sunucu-2", "I-video-sunucu-cikis", "K-video-banka-aidat", "J-video-servis"]
# 13 Aralık: zayıf aidat reklamı H yerine banka eşleşmesi videosu K; H | form duraklatılır
DURAKLAT = ["H-video-sunucu-aidat | form"]
# Boş bırakılırsa mevcut set bütçesine dokunulmaz (Pzt/Prş dağıtımı ve aylık ayar yönetir)
_B = os.environ.get("FORM_BUTCE_TL", "").strip()
BUTCE = float(_B) if _B else None
BITIS = os.environ.get("BITIS", "2026-12-31T23:59:00+0300")
ON = os.environ.get("AKTIFLESTIR") == "1"
LOG = []
METIN = ("Anaokulu ve kreşinizde yoklama, veli mesajları ve aidat takibi tek uygulamada. "
         "Formu doldurun, ekibimiz sizi arayıp KresApp'i 14 gün ücretsiz kurmanıza yardım etsin. Kredi kartı gerekmez.")


def video_of(ad_name):
    ad = next(a for a in get_all(f"{AD_ACCOUNT}/ads", fields="id,name,creative{id}") if a["name"] == ad_name)
    cr = get(ad["creative"]["id"], fields="object_story_spec,asset_feed_spec")
    afs = cr.get("asset_feed_spec") or {}
    vids = afs.get("videos") or []
    v = next((x for x in vids if any(l.get("name") == "v916" for l in x.get("adlabels", []))), vids[0] if vids else None)
    if v:
        return v["video_id"], v.get("thumbnail_hash"), v.get("thumbnail_url")
    vd = cr["object_story_spec"]["video_data"]
    return vd["video_id"], vd.get("image_hash"), vd.get("image_url")


def main():
    camps = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status") if c["name"] == CAMP
             and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    if camps:
        cid = camps[0]["id"]
        print("Kampanya var:", cid)
    else:
        cid = post(f"{AD_ACCOUNT}/campaigns", name=CAMP, objective="OUTCOME_LEADS", status="PAUSED",
                   special_ad_categories=[], is_adset_budget_sharing_enabled=False)["id"]
        print("Kampanya oluşturuldu:", cid)
    sets = get_all(f"{cid}/adsets", fields="id,name,lifetime_budget,end_time")
    if sets:
        sid = sets[0]["id"]
        if BUTCE is not None:
            post(sid, lifetime_budget=int(BUTCE * 100), end_time=BITIS)
            print("Set var, bütçe güncellendi:", sid, BUTCE)
        else:
            print("Set var, bütçeye dokunulmadı:", sid)
    else:
        tg = get(MAIN_ADSET, fields="targeting")["targeting"]
        sid = post(f"{AD_ACCOUNT}/adsets", name="Anaokulu ve kreş yöneticileri | anında form | IG", campaign_id=cid,
                   billing_event="IMPRESSIONS", optimization_goal="LEAD_GENERATION", destination_type="ON_AD",
                   bid_strategy="LOWEST_COST_WITHOUT_CAP", promoted_object={"page_id": PAGE_ID},
                   lifetime_budget=int((BUTCE or 1250) * 100), end_time=BITIS,
                   start_time=dt.datetime.now(dt.timezone.utc).isoformat(), targeting=tg, status="ACTIVE")["id"]
        print("Set oluşturuldu:", sid)
    mevcut = get_all(f"{sid}/ads", fields="id,name,status")
    have = {a["name"] for a in mevcut}
    for a in mevcut:
        if a["name"] in DURAKLAT and a["status"] == "ACTIVE":
            post(a["id"], status="PAUSED")
            print("Duraklatıldı:", a["name"])
            LOG.append(f"Duraklatıldı: {a['name']}")
    for src in KAYNAK:
        name = f"{src} | form"
        if name in have:
            continue
        vid, thash, turl = video_of(src)
        vd = {"video_id": vid, "message": METIN, "title": "14 gün ücretsiz deneyin",
              "call_to_action": {"type": "SIGN_UP", "value": {"lead_gen_form_id": FORM_ID}}}
        if thash:
            vd["image_hash"] = thash
        elif turl:
            vd["image_url"] = turl
        crid = post(f"{AD_ACCOUNT}/adcreatives", name=f"{name} kreatif",
                    object_story_spec={"page_id": PAGE_ID, "instagram_user_id": IG_USER_ID, "video_data": vd})["id"]
        aid = post(f"{AD_ACCOUNT}/ads", name=name, adset_id=sid, creative={"creative_id": crid}, status="ACTIVE")["id"]
        print("Reklam:", name, aid)
        LOG.append(f"Yeni reklam eklendi: {name}")
    post(cid, status="ACTIVE" if ON else "PAUSED")
    print("SONUÇ: kampanya", cid, "durum", "ACTIVE" if ON else "PAUSED", "bütçe", BUTCE or "değişmedi")
    yeni = [l for l in LOG if l]
    btxt = f"{BUTCE:.0f} TL" if BUTCE is not None else "bütçe değişmedi"
    mailer.send(f"KresApp reklam: anında form reklamı {'yayında' if ON else 'DURAKLATILDI'}, {btxt}",
                f"Anında form kampanyası ({cid}) şu an {'yayında' if ON else 'duraklatılmış'}.\n"
                f"Bütçe: {btxt}, bitiş {BITIS[:10]}.\n" + ("\n".join(yeni) if yeni else ""))


if __name__ == "__main__":
    main()
