"""Her ayın 29'unda Runway web kredisi yenilenince Mustafa'ya e-posta hatırlatması."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "reklam"))
import mailer

# Bu bir hatırlatma: o gün Mustafa'nın bir adımı gerekiyor, bu yüzden ayrı e-posta (turuncu şablon).
mailer.acil(
    "Runway krediniz yenilendi, Mac'te Chrome'u açın",
    "Runway web (Standart) krediniz bugün yenilendi: 625 kredi, sonraki aya devretmez.",
    ["Bugün Mac'i açık tutun ve Chrome'u açın; bu ayın 3 gerçekçi Reels klibi web kredisiyle toplu üretilecek.",
     "Dördüncü klip kendiliğinden API ile tamamlanır, sizin bir şey yapmanız gerekmez."],
    "Mac kapalı kalırsa klipler ücretli API ile üretilir ve web kredisi boşa gider.",
    tur="adim", deneme=os.environ.get("DENEME") == "true")
