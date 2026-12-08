"""Facebook sayfası + anında form kurulumu. Kaydedilmiş harcama yapmaz.
Adımlar: sayfayı portföyde bul, IG bağlantısına bak, bota sayfa görevi ver,
sayfa jetonu al, potansiyel müşteri şartnamesine bak, anında formu (yoksa) oluştur."""
import json, os
from meta import get, post, get_all, MetaError, BUSINESS_ID, IG_USER_ID

FORM_NAME = "KresApp ücretsiz deneme | anaokulu ve kreş"


def main():
    me = get("me", fields="id,name")
    print("Bot:", me.get("name"), me.get("id"))
    try:
        perms = get("me/permissions").get("data", [])
        print("Jeton izinleri:", ", ".join(p["permission"] for p in perms if p.get("status") == "granted"))
    except MetaError as e:
        print("İzinler okunamadı:", e)
    pages = []
    for edge in ("owned_pages", "client_pages"):
        try:
            for p in get_all(f"{BUSINESS_ID}/{edge}", fields="id,name,username,link,instagram_business_account"):
                p["_edge"] = edge
                pages.append(p)
        except MetaError as e:
            print(edge, "okunamadı:", e)
    for p in pages:
        print("Sayfa:", p.get("name"), p.get("id"), p.get("username"), p.get("_edge"), "IG:", p.get("instagram_business_account"))
    for edge in ("me/accounts", "act_3043099432729872/promote_pages", f"{IG_USER_ID}?fields=id,username"):
        try:
            print(edge, "->", get(edge.split("?")[0], **({"fields": "id,username"} if "?" in edge else {"fields": "id,name"})))
        except MetaError as e:
            print(edge, "okunamadı:", e)
    if not pages:
        promo = get("act_3043099432729872/promote_pages", fields="id,name").get("data", [])
        if not promo:
            print("SONUÇ: sayfa yok")
            return
        print("Portföyde değil, reklam hesabında görünüyor:", promo[0])
        try:
            print("Portföye alma:", post(f"{BUSINESS_ID}/owned_pages", page_id=promo[0]["id"]))
        except MetaError as e:
            print("Portföye alınamadı:", e)
        pages = [dict(promo[0], _edge="promote")]
    page = next((p for p in pages if "kres" in (p.get("name", "") + p.get("username", "")).lower()), pages[0])
    pid = page["id"]
    ig = (page.get("instagram_business_account") or {}).get("id")
    print("Seçilen sayfa:", page.get("name"), pid, "| IG bağlı:", ig == IG_USER_ID)
    try:
        post(f"{pid}/assigned_users", user=me["id"], tasks=["MANAGE", "CREATE_CONTENT", "MODERATE", "ADVERTISE", "ANALYZE"],
             business=BUSINESS_ID)
        print("Bota sayfa görevi verildi")
    except MetaError as e:
        print("Görev verilemedi (zaten olabilir):", e)
    try:
        ptok = get(pid, fields="access_token").get("access_token")
    except MetaError as e:
        print("SONUÇ: sayfa jetonu alınamadı:", e)
        return
    if not ptok:
        print("SONUÇ: sayfa jetonu boş")
        return
    import meta
    meta.TOKEN = ptok
    try:
        info = get(pid, fields="leadgen_tos_accepted,instagram_business_account")
        print("Şartname kabul:", info.get("leadgen_tos_accepted"), "| IG:", info.get("instagram_business_account"))
    except MetaError as e:
        print("Şartname okunamadı:", e)
    forms = get_all(f"{pid}/leadgen_forms", fields="id,name,status")
    existing = [f for f in forms if f.get("name") == FORM_NAME]
    if existing:
        print("Form zaten var:", existing[0])
        fid = existing[0]["id"]
    else:
        r = post(f"{pid}/leadgen_forms",
                 name=FORM_NAME, locale="TR_TR", block_display_for_non_targeted_viewer=True,
                 questions=[{"type": "FULL_NAME"}, {"type": "PHONE"},
                            {"type": "CUSTOM", "key": "kurum_adi", "label": "Anaokulu ve kreşinizin adı"}],
                 privacy_policy={"url": "https://kres.app/privacy.html", "link_text": "Gizlilik Politikası"},
                 context_card={"title": "KresApp'i 14 gün ücretsiz deneyin", "style": "LIST_STYLE",
                               "content": ["Yoklama, mesajlaşma, aidat takibi tek uygulamada",
                                           "Kredi kartı gerekmez",
                                           "Ekibimiz sizi arayıp kurulumu birlikte yapar"]},
                 thank_you_page={"title": "Teşekkürler", "body": "En kısa sürede sizi arayacağız.",
                                 "button_type": "VIEW_WEBSITE", "button_text": "kres.app'e git",
                                 "website_url": "https://kres.app"},
                 follow_up_action_url="https://kres.app")
        fid = r.get("id")
        print("Form oluşturuldu:", fid)
    print(f"SONUÇ: sayfa {pid}, form {fid}, IG bağlı {ig == IG_USER_ID}")
    with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
        f.write(json.dumps({"page_id": pid, "form_id": fid, "ig_linked": ig == IG_USER_ID}) + "\n")


if __name__ == "__main__":
    main()
