"""Bir iş akışı başarısız olunca: sabah raporunun Uyarılar bölümüne yazar; reklamları
etkileyen işlerde ayrıca hemen e-posta atar (aynı iş için 24 saatte en fazla bir kez).

Mustafa (8 Aralık): "herşey için zırt pırt mail atma"; ayrı e-posta yalnızca acil durumda.
"""
import datetime as dt, os, sys

sys.path.insert(0, os.path.dirname(__file__))
import mailer, olay

# Hatası reklamın yayınını/bütçesini doğrudan etkilemeyen işler: yalnızca sabah raporuna
SAKIN = {"Reklam kitleleri (yeniden hedefleme + benzer kitle)", "Reklam analizi (salt okuma)",
         "Reklam hedef seçenekleri (yalnız okuma)", "Pixel kontrol (salt okunur)", "Reklam hesap durumu"}

ad = os.environ.get("GITHUB_WORKFLOW", "iş akışı")
url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
try:
    with open("/tmp/cikti.log", encoding="utf-8", errors="replace") as f:
        satirlar = f.readlines()
except OSError:
    satirlar = []
son = "".join(satirlar[-40:]) or "(çıktı kaydı yok)"
hata = next((l.strip() for l in reversed(satirlar) if "Error" in l or "HATA" in l or "code " in l), "").split(": ", 1)[-1][:300]

gereken = ""
if "2663" in son or "customaudiences/app/tos" in son:
    gereken = ("Meta Özel Hedef Kitle şartlarını onaylayın: "
               "facebook.com/customaudiences/app/tos/?act=3043099432729872")
elif "code 190" in son:
    gereken = "Meta bağlantı jetonu geçersiz; yenilenmesi gerekiyor."

baslik = f"{ad} çalışmadı"
olay_ = {"kategori": "hata", "baslik": baslik, "ayrinti": hata or "Ayrıntı için iş kaydına bakın.", "onem": "uyari",
         "gereken": gereken}
onceki = [o for o in olay.son_olaylar(24) if o.get("kategori") == "hata" and o.get("baslik") == baslik]
kayitli = olay.kaydet(**olay_)

if (ad not in SAKIN or gereken) and not onceki:
    mailer.send(f"KresApp: {ad} HATASI",
                (f"Sizden gereken: {gereken}\n\n" if gereken else "")
                + f"'{ad}' işi başarısız oldu. Reklam ayarı bu adımda değişmemiş olabilir.\n\n"
                  f"Hata: {hata or '-'}\nAyrıntı: {url}\n\nSon çıktı:\n{son}", acil=True)
elif not kayitli:
    mailer.send(f"KresApp: {ad} HATASI", f"Hata: {hata or '-'}\nAyrıntı: {url}\n\n{son}", acil=True)
