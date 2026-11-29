"""Hedef kitleyi genişletir (Mustafa, 29 Kasım): anaokulu ve kreş yöneticileri,
çalışanları (öğretmenler) ve okul öncesi çocuğu olan veliler. Bütçe değişmez.
Mevcut reklam setinin hedeflemesini günceller; eski ilgi alanları korunur, yenileri eklenir."""
import json, re, sys
from meta import AD_ACCOUNT, CAMPAIGN_NAME, get, post, get_all, MetaError
import mailer

NEW_INTERESTS = ["Öğretmen", "Teacher", "Okul öncesi öğretmenliği", "Preschool teacher",
                 "Ebeveynlik", "Parenting", "Annelik", "Motherhood", "Babalık", "Fatherhood",
                 "Bebek ve çocuk", "Toddler", "Okul öncesi"]
FAMILY = ["preschool", "toddler"]  # Parents with preschoolers (03-05) / toddlers (01-02)
NAME = "Anaokulu ve kreş: yönetici, çalışan, veli | TR 22-55 | IG"
log = []


def say(s):
    print(s, flush=True); log.append(s)


def main():
    camps = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
             if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    adsets = get_all(f"{camps[0]['id']}/adsets", fields="id,name,targeting,daily_budget,lifetime_budget")
    for a in adsets:
        t = a["targeting"]
        fs = t.get("flexible_spec") or [{}]
        spec = dict(fs[0])
        ints = list(spec.get("interests", []))
        seen = {i["id"] for i in ints}
        say(f"Reklam seti: {a['name']} ({a['id']}), mevcut ilgi alanı: {len(ints)}")
        for q in NEW_INTERESTS:
            try:
                res = get("search", type="adinterest", q=q, locale="tr_TR", limit=2).get("data", [])
            except MetaError as e:
                say(f"'{q}' aranamadı: {e}"); continue
            for r in res[:1]:
                if (r.get("audience_size_upper_bound") or 0) > 300_000_000:
                    say(f"Atlandı (çok geniş): {q} -> {r['name']}"); continue
                if r["id"] not in seen:
                    seen.add(r["id"]); ints.append({"id": r["id"], "name": r["name"]})
                    say(f"+ ilgi: {q} -> {r['name']} (~{r.get('audience_size_upper_bound','?')})")
        fam = []
        try:
            cats = get("search", type="adTargetingCategory", **{"class": "family_statuses"}, locale="tr_TR").get("data", [])
            for c in cats:
                en = (c.get("name", "") + " " + c.get("description", "")).lower()
                if any(k in en for k in FAMILY) or re.search(r"okul öncesi|küçük çocu|01-02|03-05", en):
                    fam.append({"id": c["id"], "name": c["name"]})
                    say(f"+ veli durumu: {c['name']}")
        except MetaError as e:
            say(f"Aile durumu kategorileri alınamadı: {e}")
        spec["interests"] = ints
        if fam:
            spec["family_statuses"] = fam
        t["flexible_spec"] = [spec]
        t["age_min"], t["age_max"] = 22, 55
        for attempt in range(3):
            try:
                post(a["id"], targeting=json.dumps(t), name=NAME)
                break
            except MetaError as e:
                dead = set(re.findall(r'"deprecated_interest_id":"(\d+)"', str(e)))
                if not dead or attempt == 2:
                    raise
                spec["interests"] = [i for i in spec["interests"] if i["id"] not in dead]
                t["flexible_spec"] = [spec]
        say(f"Güncellendi: {NAME}; toplam ilgi alanı {len(spec['interests'])}, veli durumu {len(fam)}, yaş 22-55. Bütçe değişmedi.")
        try:
            est = get(f"{a['id']}/delivery_estimate", optimization_goal="LANDING_PAGE_VIEWS").get("data", [{}])[0]
            say(f"Tahmini kitle: {est.get('estimate_mau_lower_bound','?')} – {est.get('estimate_mau_upper_bound','?')} kişi")
        except MetaError as e:
            say(f"Kitle tahmini alınamadı: {e}")


try:
    main()
    mailer.send("KresApp reklam: hedef kitle genişletildi", "\n".join(log))
except Exception as e:
    mailer.send("KresApp reklam: hedef kitle güncelleme HATASI", "\n".join(log) + f"\n\nHata: {e}")
    raise
