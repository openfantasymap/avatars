"""Fetch a person's authoritative record from its publishing site.

Each gallery owns its data and publishes it statically at
`<base>/data/rulers/<id>.json`. This API fetches that on demand (small TTL
cache) and grounds the avatar on it — so grounding is the published record, not
anything the browser sends, and the galleries stay the single source of truth.
"""

import re
import time

import requests

UA = "people.ofthepast.org-avatars/1.0 (+https://github.com/openfantasymap/avatars)"
TTL_SECONDS = 300
_cache = {}   # (base_url, id) -> (ts, record|None)

# ids are slugs minted by the harvesters; lock them down so they can't escape
# the data/rulers/ path when interpolated into the fetch URL.
ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,100}$")


def valid_id(rid):
    return bool(rid and ID_RE.match(rid))


def fetch_person(base_url, rid):
    """The published record dict, or None if the site has no such person (404).
    Raises requests.RequestException on transport/5xx failure (caller maps it)."""
    key = (base_url, rid)
    now = time.time()
    hit = _cache.get(key)
    if hit and now - hit[0] < TTL_SECONDS:
        return hit[1]
    url = f"{base_url}/data/rulers/{rid}.json"
    resp = requests.get(url, timeout=10, headers={"User-Agent": UA, "Accept": "application/json"})
    if resp.status_code == 404:
        _cache[key] = (now, None)
        return None
    resp.raise_for_status()
    rec = resp.json()
    _cache[key] = (now, rec)
    return rec
