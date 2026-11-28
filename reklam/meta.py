"""Meta Marketing API için küçük yardımcılar (yalnızca stdlib)."""
import json, os, re, time, urllib.parse, urllib.request, urllib.error

API = "https://graph.facebook.com/v23.0"
TOKEN = os.environ.get("META_ACCESS_TOKEN", "")
AD_ACCOUNT = "act_3043099432729872"
BUSINESS_ID = "1878694529808232"
IG_USER_ID = "17841475671091271"
CAMPAIGN_NAME = "KresApp | 14 gün deneme | Aralık 26 (API)"


class MetaError(Exception):
    pass


def _req_once(method, path, params=None):
    params = dict(params or {})
    params["access_token"] = TOKEN
    enc = {k: (json.dumps(v) if isinstance(v, (dict, list)) else str(v)) for k, v in params.items()}
    url = f"{API}/{path.lstrip('/')}"
    data = None
    if method == "GET":
        url += "?" + urllib.parse.urlencode(enc)
    else:
        data = urllib.parse.urlencode(enc).encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            err = json.loads(body).get("error", {})
            msg = err.get("error_user_msg") or err.get("message") or body
            raise MetaError(f"{method} {path}: {msg} (code {err.get('code')}/{err.get('error_subcode')})")
        except ValueError:
            raise MetaError(f"{method} {path}: HTTP {e.code} {body[:300]}")


RATE_LIMIT_CODES = {4, 17, 32, 613, 80004}


def _req(method, path, params=None):
    """Meta hız sınırına takılınca bekleyip (1, 3, 5 dk) yeniden dener."""
    for wait in (60, 180, 300, None):
        try:
            return _req_once(method, path, params)
        except MetaError as e:
            m = re.search(r"\(code (\d+)/", str(e))
            if wait is None or not m or int(m.group(1)) not in RATE_LIMIT_CODES or method != "GET":
                raise
            print(f"Hız sınırı, {wait} sn bekleniyor: {path}", flush=True)
            time.sleep(wait)


def get(path, **params):
    return _req("GET", path, params)


def post(path, **params):
    return _req("POST", path, params)


def get_all(path, **params):
    out = []
    res = get(path, **params)
    while True:
        out.extend(res.get("data", []))
        nxt = res.get("paging", {}).get("next")
        if not nxt:
            return out
        with urllib.request.urlopen(nxt, timeout=60) as r:
            res = json.loads(r.read().decode())
