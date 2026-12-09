"""Meta reklam hesabı ve portföy sağlık kontrolü (salt okuma).
Kişisel/finansal veri yazmaz: kart bilgisi, isim, telefon basılmaz."""
import json, time
from meta import AD_ACCOUNT, BUSINESS_ID, IG_USER_ID, TOKEN, get, MetaError

PIXEL = "1673143057494621"
PAGE = "1506468325882247"
def dene(ad, f):
    try:
        r = f()
        print(f"[{ad}]", json.dumps(r, ensure_ascii=False, default=str))
    except MetaError as e:
        print(f"[{ad}] HATA: {e}")

STATUS = {1:"ACTIVE",2:"DISABLED",3:"UNSETTLED",7:"PENDING_RISK_REVIEW",8:"PENDING_SETTLEMENT",9:"IN_GRACE_PERIOD",100:"PENDING_CLOSURE",101:"CLOSED",201:"ANY_ACTIVE",202:"ANY_CLOSED"}

def hesap():
    a = get(AD_ACCOUNT, fields="account_status,disable_reason,amount_spent,balance,spend_cap,currency,is_prepay_account,"
            "funding_source_details,has_advertiser_opted_in_odax,min_daily_budget,business_country_code,timezone_name,"
            "user_tasks,is_personal,offsite_pixels_tos_accepted,tos_accepted,user_tos_accepted")
    fs = a.pop("funding_source_details", None) or {}
    a["funding_type"] = fs.get("type")
    a["funding_var"] = bool(fs)
    a["account_status_ad"] = STATUS.get(a.get("account_status"))
    return a
dene("HESAP", hesap)
dene("PORTFOY", lambda: get(BUSINESS_ID, fields="name,verification_status,vertical,created_time"))
def jeton():
    d = get("debug_token", input_token=TOKEN).get("data", {})
    e = d.get("expires_at")
    return {"type": d.get("type"), "is_valid": d.get("is_valid"), "expires_at": e,
            "kalan_gun": None if not e else round((e - time.time())/86400, 1),
            "data_access_expires_at": d.get("data_access_expires_at"), "scopes": d.get("scopes")}
dene("JETON", jeton)
dene("PIXEL", lambda: get(PIXEL, fields="name,is_unavailable,last_fired_time,data_use_setting,automatic_matching_fields,first_party_cookie_status,enable_automatic_matching"))
dene("PIXEL_SAATLIK", lambda: [{"saat": x.get("start_time"), "toplam": sum(int(d.get("count",0)) for d in x.get("data",[]))} for x in get(f"{PIXEL}/stats", aggregation="event", start_time=int(time.time())-36*3600).get("data", [])][-36:])
dene("HESAP_ODEME", lambda: {k: (v if k!="funding_source_details" else bool(v)) for k,v in get(AD_ACCOUNT, fields="funding_source,funding_source_details,next_bill_date,amount_spent").items() if k!="funding_source"})
dene("SAYFA", lambda: get(PAGE, fields="name,is_published,verification_status,can_post,has_transitioned_to_new_page_experience"))
dene("IG", lambda: get(IG_USER_ID, fields="username,followers_count,media_count"))
dene("LEADGEN_TOS", lambda: get(PAGE, fields="leadgen_tos_accepted"))
def reklamlar():
    out = []
    for ad in get(f"{AD_ACCOUNT}/ads", fields="name,effective_status,ad_review_feedback,issues_info", limit=100).get("data", []):
        if ad.get("effective_status") in ("DISAPPROVED","WITH_ISSUES","PENDING_REVIEW","PENDING_BILLING_INFO") or ad.get("ad_review_feedback") or ad.get("issues_info"):
            out.append(ad)
    return {"sorunlu_reklam": out}
dene("REKLAMLAR", reklamlar)
dene("SETLER_SORUN", lambda: [s for s in get(f"{AD_ACCOUNT}/adsets", fields="name,effective_status,issues_info", limit=100).get("data", []) if s.get("issues_info")])
dene("KAMPANYA_SORUN", lambda: [s for s in get(f"{AD_ACCOUNT}/campaigns", fields="name,effective_status,issues_info", limit=100).get("data", []) if s.get("issues_info")])
dene("KAMPANYALAR", lambda: [{k:c.get(k) for k in ("name","effective_status","lifetime_budget","stop_time")} for c in get(f"{AD_ACCOUNT}/campaigns", fields="name,effective_status,lifetime_budget,stop_time", limit=50).get("data", [])])
