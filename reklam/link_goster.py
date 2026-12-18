"""Salt okuma: karar kampanyasi reklamlarinin hedef linkleri."""
from meta import get_all
for ad in get_all("120250698670190320/ads", fields="name,creative{object_story_spec,asset_feed_spec,link_url,url_tags}", limit=50):
    c = ad.get("creative", {})
    oss = c.get("object_story_spec", {})
    link = (oss.get("video_data", {}).get("call_to_action", {}).get("value", {}).get("link")
            or oss.get("link_data", {}).get("link") or c.get("link_url"))
    print(ad["name"], "|", link, "|", c.get("url_tags"))
