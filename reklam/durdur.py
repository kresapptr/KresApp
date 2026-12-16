"""Mustafa 16 Aralık: tüm reklamları durdur (ikinci bir emre kadar). Yalnızca PAUSED yazar."""
import meta

ACT = "act_3043099432729872"
for c in meta.get_all(f"{ACT}/campaigns", fields="name,effective_status,status"):
    if c["status"] == "ACTIVE":
        meta.post(c["id"], status="PAUSED")
        print("DURDURULDU:", c["name"])
    else:
        print("zaten kapalı:", c["name"], c["status"])
for s in meta.get_all(f"{ACT}/adsets", fields="name,status"):
    if s["status"] == "ACTIVE":
        meta.post(s["id"], status="PAUSED")
        print("set durduruldu:", s["name"])
print("SON DURUM:")
for c in meta.get_all(f"{ACT}/campaigns", fields="name,effective_status"):
    print(" ", c["name"], c["effective_status"])
