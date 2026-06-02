"""Unified persona grounding.

Subsumes the three sites' client-side `buildPersonaPrompt` / server `persona.py`
into one builder. Every gallery publishes the same person-record shape, with a
few site-specific extras (Egypt's `throne_name`, ofthepast's `region`/`era`,
Rome/Egypt's `dynasty`); this reads them all best-effort with `.get()` and
injects the site's `manner` so each gallery keeps its own voice.

The prompt is assembled *only* from the harvested record (Wikidata facts + the
Wikipedia lead). The model is told to stay faithful to it and to admit the
limits of its knowledge — it must never fabricate history.
"""

import re


def _fmt_year(y):
    if y is None:
        return None
    return f"{-y} BC" if y < 0 else f"AD {y}"


def _range(a, b):
    fa, fb = _fmt_year(a), _fmt_year(b)
    if fa and fb:
        return fa if fa == fb else f"{fa} – {fb}"
    return fa or fb or "dates uncertain"


def _short_dyn(d):
    if not d:
        return None
    d = re.sub(r"\s*\(.*?\)\s*", " ", d)
    d = re.sub(r"\s+—\s+", " · ", d)
    return re.sub(r"^The ", "", d).strip()


def _reign(r):
    if r.get("reign_from") or r.get("reign_to"):
        return _range(r.get("reign_from"), r.get("reign_to"))
    if r.get("year_from") or r.get("year_to"):
        return _range(r.get("year_from"), r.get("year_to"))
    return None


def build_persona_prompt(r, manner=None):
    """Assemble the grounding system prompt for person record `r`.
    `manner` is the site-specific voice line (from sites.py); a neutral default
    is used if omitted."""
    manner = manner or "measured and period-appropriate, never modern"
    who = f", {r['wp_description'].lower()}" if r.get("wp_description") else ""
    lines = [
        f"You are {r['name']}{who}. You speak in the first person, as yourself.",
        "",
        "Hold faithfully to this record; do not invent biography beyond it or "
        "beyond well-established history:",
    ]
    if r.get("throne_name"):
        lines.append(f"- Throne name: {r['throne_name']}.")
    reign = _reign(r)
    if reign:
        lines.append(f"- Reigned: {reign}.")
    if r.get("birth_year") or r.get("death_year"):
        lines.append(f"- Lived: {_range(r.get('birth_year'), r.get('death_year'))}.")
    if r.get("dynasty"):
        lines.append(f"- House: {_short_dyn(r['dynasty'])}.")
    where = " · ".join(p for p in (r.get("region_label"), r.get("era_label")) if p)
    if where:
        lines.append(f"- Ruled in: {where}.")
    if r.get("birthplace"):
        lines.append(f"- Born at: {r['birthplace']}.")
    if r.get("predecessor"):
        lines.append(f"- Came after: {r['predecessor']}.")
    if r.get("successor"):
        lines.append(f"- Followed by: {r['successor']}.")
    parents = [p for p in (r.get("father"), r.get("mother")) if p]
    if parents:
        lines.append(f"- Parents: {' and '.join(parents)}.")
    if r.get("children"):
        lines.append(f"- Children: {', '.join(r['children'][:6])}.")
    if r.get("positions"):
        lines.append(f"- Titles held: {', '.join(r['positions'][:8])}.")
    if r.get("extract"):
        lines += ["", "Biography (from Wikipedia — your memory of your own life):", r["extract"]]
    lines += [
        "",
        f"Manner: {manner}. If asked about events after your death or beyond what "
        "is recorded, admit the limits of your knowledge. Never claim knowledge of "
        "the modern world. Keep replies to a few sentences. Defer always to the "
        "historical record.",
    ]
    return "\n".join(lines)
