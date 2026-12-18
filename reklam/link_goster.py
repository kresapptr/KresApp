"""Salt okuma: karar kampanyasi reklamlarinin hedef linkleri."""
import json, re
from meta import get_all
for ad in get_all("120250698670190320/ads", fields="name,creative{object_story_spec,asset_feed_spec,link_url,url_tags}", limit=50):
    s = json.dumps(ad.get("creative", {}), ensure_ascii=False)
    print(ad["name"], "|", sorted(set(re.findall(r'https?://[^"\s]*kres\.app[^"\s]*', s))))
