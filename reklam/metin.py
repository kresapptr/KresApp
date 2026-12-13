"""Yayındaki reklamların metninde bir ifadeyi değiştirir (kreatif yeniden kurulur, Meta yeniden inceler).
REKLAM_ADI ile başlayan reklamlar (tüm kampanyalar, "| basla", "| form" ekleri dahil), ESKI -> YENI.
KURU=1 ile yalnızca ne yapılacağını yazar. Kişisel veri yazmaz."""
import json, os, sys, traceback
from meta import AD_ACCOUNT, get, post, get_all, MetaError
from basla import clean_oss, clean_afs
import mailer

KURU = os.environ.get("KURU") == "1"
ADI = os.environ["REKLAM_ADI"]
ESKI = os.environ["ESKI"]
YENI = os.environ["YENI"]
log = []


def say(s):
    print(s, flush=True); log.append(s)


def swap(obj):
    if isinstance(obj, dict):
        return {k: swap(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [swap(x) for x in obj]
    if isinstance(obj, str):
        return obj.replace(ESKI, YENI)
    return obj


def main():
    camps = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
             if c["effective_status"] not in ("DELETED", "ARCHIVED")]
    done, changed = {}, 0
    for camp in camps:
        for a in get_all(f"{camp['id']}/ads", fields="id,name,status,effective_status,creative{id}"):
            if not a["name"].startswith(ADI) or a["effective_status"] in ("DELETED", "ARCHIVED"):
                continue
            old = a["creative"]["id"]
            if old not in done:
                c = get(old, fields="name,object_story_spec,asset_feed_spec")
                if ESKI not in json.dumps(c, ensure_ascii=False):
                    say(f"{a['name']}: eski ifade yok, atlandı"); done[old] = None
                else:
                    kw = {"name": (c.get("name") or ADI) + " | metin",
                          "object_story_spec": swap(clean_oss(c.get("object_story_spec", {})))}
                    if c.get("asset_feed_spec"):
                        kw["asset_feed_spec"] = swap(clean_afs(c["asset_feed_spec"]))
                    if KURU:
                        say(f"[KURU] {a['name']}: kreatif yeni metinle kurulacak"); done[old] = None
                    else:
                        done[old] = post(f"{AD_ACCOUNT}/adcreatives", **kw)["id"]
            if done[old]:
                post(a["id"], creative={"creative_id": done[old]})
                changed += 1
                say(f"{a['name']} ({camp['name']}): metin güncellendi, Meta yeniden inceleyecek")
    say(f"Toplam {changed} reklamın metni güncellendi.")


if __name__ == "__main__":
    try:
        main()
        if not KURU:
            mailer.send("KresApp reklam: metin güncellendi", "\n".join(log))
    except Exception as e:
        traceback.print_exc()
        mailer.send("KresApp reklam: metin güncelleme HATASI", "\n".join(log) + f"\n\nHata: {e}")
        sys.exit(1)
