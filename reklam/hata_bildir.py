"""Bir iş akışı başarısız olunca mxsoysal@gmail.com'a e-posta atar.

İş akışlarında son adım olarak `if: failure()` ile çalışır; adımların çıktısı
/tmp/cikti.log'a yazılmışsa son satırlarını e-postaya ekler.
"""
import os, sys

sys.path.insert(0, os.path.dirname(__file__))
import mailer

ad = os.environ.get("GITHUB_WORKFLOW", "iş akışı")
url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
try:
    with open("/tmp/cikti.log", encoding="utf-8", errors="replace") as f:
        son = "".join(f.readlines()[-40:])
except OSError:
    son = "(çıktı kaydı yok)"

ipucu = []
if "2663" in son or "customaudiences/app/tos" in son or "Custom Audience" in son:
    ipucu.append("Sizden beklenen: Meta Özel Hedef Kitle şartlarını onaylayın: "
                 "https://www.facebook.com/customaudiences/app/tos/?act=3043099432729872 "
                 "Onaylanınca bu iş kendiliğinden düzelir.")
if "190" in son and ("token" in son.lower() or "OAuth" in son):
    ipucu.append("Meta jetonu geçersiz görünüyor; yenilenmesi gerekiyor.")

body = (f"'{ad}' işi başarısız oldu.\n\n"
        + ("\n".join(ipucu) + "\n\n" if ipucu else "")
        + f"Ayrıntı: {url}\n\nSon çıktı:\n{son}")
mailer.send(f"KresApp: {ad} HATASI", body)
