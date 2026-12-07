"""Ek harcama olmadan doğru kişilere daha çok ulaşmak (Mustafa, 7 Aralık).

Aynı kampanyada, aynı toplam bütçe içinde (CBO) iki ek reklam seti:
1) "Yeniden hedefleme": son 30 günde kres.app'i ziyaret edenler + son 365 günde
   @kres.app Instagram hesabıyla / reklamlarıyla etkileşenler. Zaten ilgi gösterdiler.
2) "Benzer kitle": etkileşenlere en çok benzeyen %1 Türkiye kitlesi (kaynak >=100 kişi olunca).
Her yeni sete, yayındaki sunuculu reklamların kopyası eklenir. Betik tekrar çalıştırılabilir:
var olanı yeniden kurmaz. Her gün çalışır; benzer kitle, kaynak dolunca kendiliğinden açılır.
"""
import sys, traceback
from meta import AD_ACCOUNT, CAMPAIGN_NAME, IG_USER_ID, get, post, get_all, MetaError
import mailer

PIXEL = "1673143057494621"
WEB = "KresApp site ziyaretçileri 30 gün"
ENG = "KresApp Instagram etkileşenler 365 gün"
LAL = "KresApp benzer %1 TR (etkileşenler)"
RT_SET = "Yeniden hedefleme: site + Instagram etkileşen | TR | IG"
LAL_SET = "Benzer kitle %1: etkileşenlere benzeyenler | TR 22-55 | IG"
log = []


def say(s):
    print(s, flush=True); log.append(s)


def audiences():
    return {a["name"]: a for a in get_all(f"{AD_ACCOUNT}/customaudiences",
            fields="id,name,approximate_count_lower_bound,approximate_count_upper_bound,operation_status")}


def ensure_audiences():
    have = audiences()
    if WEB not in have:
        rule = {"inclusions": {"operator": "or", "rules": [{
            "event_sources": [{"id": PIXEL, "type": "pixel"}], "retention_seconds": 30 * 86400,
            "filter": {"operator": "and", "filters": [{"field": "url", "operator": "i_contains", "value": "kres.app"}]}}]}}
        post(f"{AD_ACCOUNT}/customaudiences", name=WEB, rule=rule, prefill=1,
             description="Pixel: son 30 gün kres.app ziyaretçileri")
        say(f"Özel kitle oluşturuldu: {WEB}")
    if ENG not in have:
        rule = {"inclusions": {"operator": "or", "rules": [{
            "event_sources": [{"id": IG_USER_ID, "type": "ig_business"}], "retention_seconds": 365 * 86400,
            "filter": {"operator": "and", "filters": [{"field": "event", "operator": "eq", "value": "ig_business_profile_all"}]}}]}}
        post(f"{AD_ACCOUNT}/customaudiences", name=ENG, rule=rule, prefill=1,
             description="@kres.app hesabı veya reklamlarıyla etkileşen herkes")
        say(f"Özel kitle oluşturuldu: {ENG}")
    have = audiences()
    eng = have.get(ENG, {})
    size = int(eng.get("approximate_count_lower_bound") or 0)
    print(f"Etkileşen kitlesi ~{size}, site ~{have.get(WEB, {}).get('approximate_count_lower_bound')}")
    if LAL not in have and eng and size >= 100:
        post(f"{AD_ACCOUNT}/customaudiences", name=LAL, subtype="LOOKALIKE", origin_audience_id=eng["id"],
             lookalike_spec={"type": "similarity", "ratio": 0.01, "country": "TR"})
        say(f"Benzer kitle oluşturuldu: {LAL} (kaynak ~{size} kişi)")
        have = audiences()
    elif LAL not in have:
        print("Benzer kitle için kaynak henüz küçük (en az 100), sonra denenecek.")
    return have


def main():
    camp = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
            if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")][0]
    have = ensure_audiences()
    sets = get_all(f"{camp['id']}/adsets", fields="id,name,effective_status,targeting,billing_event,optimization_goal,"
                   "destination_type,start_time,end_time,promoted_object")
    live = [s for s in sets if s["effective_status"] not in ("DELETED", "ARCHIVED")]
    main_set = [s for s in live if s["name"].startswith("Anaokulu ve kreş: yönetici")][0]
    base = {k: v for k, v in main_set["targeting"].items() if k not in ("flexible_spec", "custom_audiences", "excluded_custom_audiences")}
    wanted = [(RT_SET, "yeniden", [have[x]["id"] for x in (WEB, ENG) if x in have], {"age_min": 22, "age_max": 65})]
    if LAL in have:
        wanted.append((LAL_SET, "benzer", [have[LAL]["id"]], {}))
    ads = get_all(f"{camp['id']}/ads", fields="id,name,adset_id,effective_status,creative{id}")
    src = [a for a in ads if a["adset_id"] == main_set["id"] and "sunucu" in a["name"] and a["effective_status"] in ("ACTIVE", "IN_PROCESS", "PENDING_REVIEW")]
    for name, tag, aud_ids, extra in wanted:
        if not aud_ids or any(s["name"] == name for s in live):
            continue
        tg = dict(base, custom_audiences=[{"id": i} for i in aud_ids], **extra)
        params = dict(name=name, campaign_id=camp["id"], billing_event=main_set["billing_event"],
                      optimization_goal=main_set["optimization_goal"], targeting=tg, status="ACTIVE",
                      end_time=main_set["end_time"])
        if main_set.get("destination_type"):
            params["destination_type"] = main_set["destination_type"]
        sid = post(f"{AD_ACCOUNT}/adsets", **params)["id"]
        say(f"Yeni reklam seti: {name} ({sid}), bitiş {main_set['end_time'][:10]}, aynı toplam bütçe")
        for a in src:
            post(f"{AD_ACCOUNT}/ads", name=f"{a['name']} | {tag}", adset_id=sid,
                 creative={"creative_id": a["creative"]["id"]}, status="ACTIVE")
            say(f"  reklam kopyalandı: {a['name']} | {tag}")
    if log:
        mailer.send("KresApp reklam: yeni kitleler", "\n".join(log) +
                    "\n\nToplam bütçe değişmedi; Meta bütçeyi setler arasında en iyi sonuca göre dağıtır.")


try:
    main()
except MetaError as e:
    traceback.print_exc()
    sys.exit(str(e))
