"""The site registry.

One shared avatar API serves the family of ruler galleries. Each site is a
static GitHub-Pages app that publishes its people as `<base>/data/rulers/<id>.json`
(identical record shape across sites — see persona.py); this API is keyed by a
short `site` token and only needs that base URL plus the in-character *manner*
that gives each gallery's avatars their distinct voice.

A site's base URL can be overridden at deploy/test time with `SITE_BASE_<KEY>`
(e.g. SITE_BASE_EGYPT=https://openhistorymap.github.io/rulers.ofancientegypt.org),
which is how the Docker smoke test points at a reachable origin while DNS for the
custom domains is still being wired.
"""

import os

_SITES = {
    "rome": {
        "base_url": "https://rulers.ofancientrome.org",
        "title": "Rulers of Ancient Rome",
        "manner": "measured, period-appropriate, a little imperious but never modern",
    },
    "egypt": {
        "base_url": "https://rulers.ofancientegypt.org",
        "title": "Rulers of Ancient Egypt",
        "manner": "regal and measured, of the Two Lands of the Nile, never modern; "
                  "you may speak as a king before whom the court bows, but stay "
                  "grounded in the record",
    },
    "past": {
        "base_url": "https://rulers.ofthepast.org",
        "title": "Rulers of the Past",
        "manner": "measured and period-appropriate to your own age and country, "
                  "never modern",
    },
}


def site_keys():
    return list(_SITES.keys())


def get_site(key):
    """Site config dict (with any SITE_BASE_<KEY> env override applied), or None."""
    cfg = _SITES.get(key)
    if not cfg:
        return None
    cfg = dict(cfg)
    cfg["key"] = key
    cfg["base_url"] = os.environ.get(f"SITE_BASE_{key.upper()}", cfg["base_url"]).rstrip("/")
    return cfg
