"""Bir iş akışı başarısız olunca: sabah raporunun Uyarılar bölümüne yazar; reklamları
etkileyen işlerde ayrıca hemen e-posta atar (aynı iş için 24 saatte en fazla bir kez).

Mustafa (8 Aralık): "herşey için zırt pırt mail atma"; ayrı e-posta yalnızca acil durumda.
"""
import datetime as dt, os, sys

sys.path.insert(0, os.path.dirname(__file__))
import mailer, olay

# Hatası reklamın yayınını/bütçesini doğrudan etkilemeyen işler: yalnızca sabah raporuna
SAKIN = {"Reklam kitleleri (yeniden hedefleme + benzer kitle)", "Reklam analizi (salt okuma)", "Reklam durum özeti (salt okuma)",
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

# Dost başlık + yapılacaklar (Mustafa'ya teknik metin gösterilmez)
gereken, adimlar = "", []
ne_oldu = f"“{ad}” otomatik işi bu sabah tamamlanamadı. Reklam ayarları bu adımda değişmemiş olabilir."
etki = "Bu iş tekrar çalışana kadar ilgili değişiklik yapılmıyor; yayındaki reklamlar sürüyor."
if "2663" in son or "customaudiences/app/tos" in son:
    gereken = ("Meta Özel Hedef Kitle şartlarını onaylayın: "
               "facebook.com/customaudiences/app/tos/?act=3043099432729872")
    ne_oldu = "Meta, sitenizi ziyaret edenlere yeniden reklam göstermemiz için kitle şartlarının onaylanmasını bekliyor."
    etki = "Yeniden hedefleme ve benzer kitle reklamları açılamıyor; diğer reklamlar sürüyor."
    adimlar = [("Meta'nın Özel Hedef Kitle şartlarını açıp “Kabul ediyorum”a basın.",
                "https://www.facebook.com/customaudiences/app/tos/?act=3043099432729872", "Şartları aç"),
               "Onaydan sonra bir şey yapmanız gerekmiyor; ertesi sabah kitleler kendiliğinden kurulur."]
elif "code 190" in son:
    gereken = "Meta bağlantı jetonu geçersiz; yenilenmesi gerekiyor."
    ne_oldu = "Meta ile bağlantımızı sağlayan erişim anahtarı geçersiz oldu."
    etki = "Reklam raporu, bütçe ayarları, form kayıtları ve Instagram paylaşımları durabilir."
    adimlar = [("Meta İşletme ayarlarında “kresapp-bot” sistem kullanıcısı için yeni bir erişim anahtarı oluşturun.",
                "https://business.facebook.com/settings/system-users", "İşletme ayarlarını aç"),
               "Bize proje sohbetinden haber verin; anahtarı yerine koymanız için adım adım yol gösterelim."]
if not adimlar:
    adimlar = ["Şu an bir şey yapmanız gerekmiyor. Yarın da düzelmezse proje sohbetine “düzelt” yazmanız yeterli."]

baslik = f"{ad} çalışmadı"
olay_ = {"kategori": "hata", "baslik": baslik, "ayrinti": hata or "Ayrıntı için iş kaydına bakın.", "onem": "uyari",
         "gereken": gereken}
onceki = [o for o in olay.son_olaylar(24) if o.get("kategori") == "hata" and o.get("baslik") == baslik]
kayitli = olay.kaydet(**olay_)

if ((ad not in SAKIN or gereken) and not onceki) or not kayitli:
    mailer.acil(baslik, ne_oldu, adimlar, etki, url)
