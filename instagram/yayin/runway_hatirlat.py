"""Her ayın 29'unda Runway web kredisi yenilenince Mustafa'ya e-posta hatırlatması."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "reklam"))
from mailer import send

deneme = os.environ.get("DENEME") == "true"
konu = "Runway web kredisi yenilendi, Mac'te Chrome'u açın"
if deneme:
    konu = "[Deneme] " + konu
govde = (
    "Merhaba,\n\n"
    "Runway web (Standart) krediniz bugün yenilendi: 625 kredi, devretmez.\n\n"
    "Yapmanız gereken tek şey: Mac'i açık tutup Chrome'u açmak. "
    "Bu ayın gerçekçi Reels klipleri (3 klip) web kredisiyle toplu üretilecek, "
    "dördüncü klip API ile tamamlanacak.\n\n"
    "Mac kapalı kalırsa klipler API ile üretilir ve web kredisi boşa gider.\n\n"
    "KresApp Instagram otomasyonu"
)
if deneme:
    govde = "Bu bir deneme e-postasıdır, şu an bir şey yapmanız gerekmiyor.\n\n" + govde
send(konu, govde)
