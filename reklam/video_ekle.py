"""Yayındaki kampanyanın reklam setine video reklam ekler (mevcut bütçe içinde).
Video, herkese açık depodaki dosyadan file_url ile yüklenir. 4:5 akışa, 9:16 hikâye/reels'e."""
import base64, os, pathlib, sys, time, traceback
from meta import AD_ACCOUNT, CAMPAIGN_NAME, IG_USER_ID, get, post, get_all, MetaError
import mailer

NAME = os.environ.get("REKLAM_ADI", "D-video-tek-uygulama")
DIR = os.environ.get("REKLAM_KLASOR", "reklam-02")
ROOT = pathlib.Path(__file__).resolve().parent.parent / "instagram" / DIR
RAW = f"https://raw.githubusercontent.com/kresapptr/KresApp/main/instagram/{DIR}/"
UTM = "https://kres.app/?utm_source=instagram&utm_medium=paid_social&utm_campaign=deneme_14gun_aralik26&utm_content={}#signup"
TITLE = "14 gün ücretsiz deneyin"
DESC = "Kredi kartı gerekmez."
BODY = os.environ.get("REKLAM_METIN") or ("WhatsApp grupları, Excel tabloları, dekont fotoğrafları, kâğıt yoklama… Anaokulunuzu ve kreşinizi tek uygulamadan yönetin.\n\n"
        "Kartlı giriş ile yoklama, bankadan eşleşen aidat, günlük rapor ve numara vermeden görüşme. "
        "Kurumlar için 14 gün ücretsiz, kredi kartı gerekmez.")
log = []


def say(s):
    print(s, flush=True)
    log.append(s)


def upload_video(fname):
    vid = post(f"{AD_ACCOUNT}/advideos", file_url=RAW + fname, name=f"{NAME} {fname}")["id"]
    say(f"Video yükleniyor: {fname} ({vid})")
    for _ in range(60):
        st = get(vid, fields="status").get("status", {})
        if st.get("video_status") == "ready":
            say(f"Video hazır: {fname}")
            return vid
        if st.get("video_status") == "error":
            raise MetaError(f"Video işlenemedi: {fname} {st}")
        time.sleep(10)
    raise MetaError(f"Video 10 dakikada hazır olmadı: {fname}")


def upload_image(fname):
    data = base64.b64encode((ROOT / fname).read_bytes()).decode()
    return list(post(f"{AD_ACCOUNT}/adimages", bytes=data)["images"].values())[0]["hash"]


def set_tag(n):
    return "yeniden" if "Yeniden" in n else "benzer" if "Benzer" in n else "sayfa"


def main():
    camps = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
             if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    if not camps:
        raise SystemExit("Kampanya bulunamadı.")
    camp = camps[0]
    adsets = get_all(f"{camp['id']}/adsets", fields="id,name,effective_status")
    adset = [a for a in adsets if a["name"].startswith("Anaokulu ve kreş: yönetici")][0]
    say(f"Kampanya {camp['id']} ({camp['effective_status']}), reklam seti {adset['id']} ({adset['effective_status']})")
    for a in get_all(f"{camp['id']}/ads", fields="id,name,effective_status"):
        if a["name"] == NAME and a["effective_status"] not in ("DELETED", "ARCHIVED"):
            raise SystemExit(f"{NAME} zaten var: {a['id']} ({a['effective_status']})")
    v45, v916 = upload_video(f"kresapp-{DIR}-4x5.mp4"), upload_video(f"kresapp-{DIR}-9x16.mp4")
    t45, t916 = upload_image(f"kresapp-{DIR}-kapak-4x5.jpg"), upload_image(f"kresapp-{DIR}-kapak.jpg")
    link = UTM.format(NAME)
    oss = {"instagram_user_id": IG_USER_ID}
    afs = {
        "videos": [{"video_id": v45, "thumbnail_hash": t45, "adlabels": [{"name": "v45"}]},
                   {"video_id": v916, "thumbnail_hash": t916, "adlabels": [{"name": "v916"}]}],
        "bodies": [{"text": BODY}], "titles": [{"text": TITLE}], "descriptions": [{"text": DESC}],
        "link_urls": [{"website_url": link}], "call_to_action_types": ["SIGN_UP"], "ad_formats": ["SINGLE_VIDEO"],
        "asset_customization_rules": [
            {"customization_spec": {"publisher_platforms": ["instagram"], "instagram_positions": ["stream", "explore", "explore_home", "profile_feed"]},
             "video_label": {"name": "v45"}, "priority": 1},
            {"customization_spec": {"publisher_platforms": ["instagram"], "instagram_positions": ["story", "reels"]},
             "video_label": {"name": "v916"}, "priority": 2},
        ],
    }
    try:
        cid = post(f"{AD_ACCOUNT}/adcreatives", name=f"{NAME} kreatif", object_story_spec=oss, asset_feed_spec=afs)["id"]
        say("Kreatif: akışta 4:5, hikâye/reels'te 9:16 video")
    except MetaError as e:
        say(f"Yerleşime göre video kurulamadı ({e}); tek video (9:16) deneniyor.")
        oss["video_data"] = {"video_id": v916, "image_hash": t916, "message": BODY, "title": TITLE, "link_description": DESC,
                             "call_to_action": {"type": "SIGN_UP", "value": {"link": link}}}
        cid = post(f"{AD_ACCOUNT}/adcreatives", name=f"{NAME} kreatif", object_story_spec=oss)["id"]
        say("Kreatif: tek video 9:16")
    ad = post(f"{AD_ACCOUNT}/ads", name=NAME, adset_id=adset["id"], creative={"creative_id": cid}, status="ACTIVE")["id"]
    say(f"Reklam {NAME}: {ad} AKTİF (bütçe değişmedi, aynı reklam setinde). Meta incelemesinden sonra gösterilir.")
    for other in adsets:
        if other["id"] != adset["id"] and other["effective_status"] not in ("DELETED", "ARCHIVED"):
            x = post(f"{AD_ACCOUNT}/ads", name=f"{NAME} | {set_tag(other['name'])}", adset_id=other["id"], creative={"creative_id": cid}, status="ACTIVE")["id"]
            say(f"Aynı reklam {other['name']} setine de eklendi: {x}")
    time.sleep(5)
    say(f"Durum: {get(ad, fields='effective_status').get('effective_status')}")


if __name__ == "__main__":
    try:
        main()
        mailer.send("KresApp reklam: video reklam eklendi", "\n".join(log))
    except Exception as e:
        traceback.print_exc()
        mailer.send("KresApp reklam: video reklam HATASI", "\n".join(log) + f"\n\nHata: {e}")
        sys.exit(1)
