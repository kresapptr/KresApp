"""Tek seferlik: yinelenen Instagram paylaşımlarını listeler ve verilen kopyaları siler.

Kullanım: temizle.py                 son paylaşımları ve hikâyeleri listele
          temizle.py ID [ID ...]     listele, sonra bu kopyaları sil
Bir gönderi yalnızca aynı açıklamayla başka bir gönderi kalıyorsa silinir;
bir hikâye yalnızca en az bir başka hikâye yayındaysa silinir.
"""
import os, sys

D = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(D, "..", "..", "reklam"))
from meta import get, _req, IG_USER_ID, MetaError


def main():
    sil = sys.argv[1:]
    medya = get(f"{IG_USER_ID}/media", fields="id,caption,timestamp,media_product_type,like_count,comments_count,permalink", limit=15).get("data", [])
    hikaye = get(f"{IG_USER_ID}/stories", fields="id,timestamp,media_type").get("data", [])
    print("GÖNDERİLER")
    for m in medya:
        print(" ", m["id"], m["timestamp"], m.get("media_product_type"), m.get("like_count"), m.get("comments_count"), (m.get("caption") or "")[:40].replace("\n", " "), m.get("permalink"))
    print("HİKÂYELER")
    for h in hikaye:
        print(" ", h["id"], h["timestamp"], h.get("media_type"))
    silinen = set()
    for i in sil:
        m = next((x for x in medya if x["id"] == i), None)
        h = next((x for x in hikaye if x["id"] == i), None)
        if m:
            es = [x for x in medya if x["id"] != i and x["id"] not in silinen and (x.get("caption") or "").strip() == (m.get("caption") or "").strip()]
            if not es:
                print("SİLİNMEDİ (başka kopyası yok):", i)
                continue
        elif h:
            if not [x for x in hikaye if x["id"] != i and x["id"] not in silinen]:
                print("SİLİNMEDİ (başka hikâye yok):", i)
                continue
        else:
            print("SİLİNMEDİ (listede yok):", i)
            continue
        try:
            print("silindi:", i, _req("DELETE", i))
            silinen.add(i)
        except MetaError as e:
            print("SİLİNEMEDİ:", i, e)


if __name__ == "__main__":
    main()
