"""people.ofthepast.org — the shared avatars API.

One service behind every ruler gallery (rulers.ofancientrome.org,
rulers.ofancientegypt.org, rulers.ofthepast.org). It grounds an in-character
avatar on a person's *published* record and answers through an OpenAI-compatible
model. It never fabricates history: the grounding is the harvested record, and a
missing key/model yields a clear 503 rather than an invented reply.

Routes:
  GET  /                         health + whether the model is configured
  GET  /sites                    the site keys this API serves
  GET  /chat/{site}/{id}/persona the exact grounding system prompt (preview)
  POST /chat/{site}/{id}         {messages:[{role,content}]} -> {reply}

CORS is wide open, matching the other public OHM/OFM APIs. Run locally:
    uvicorn avatars.main:app --host 0.0.0.0 --port 8000
"""

import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import data, llm
from .persona import build_persona_prompt
from .sites import get_site, site_keys

app = FastAPI(title="people.ofthepast.org — Avatars", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_MESSAGES = 24          # keep the tail of a conversation; ignore the rest
MAX_CONTENT = 4000         # per-message character cap


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


def _resolve(site, rid):
    """(site_cfg, record) for a chat-ready person, or raise the right HTTPError."""
    cfg = get_site(site)
    if not cfg:
        raise HTTPException(404, f"unknown site '{site}' (have: {', '.join(site_keys())})")
    if not data.valid_id(rid):
        raise HTTPException(400, "malformed id")
    try:
        rec = data.fetch_person(cfg["base_url"], rid)
    except requests.RequestException as e:
        raise HTTPException(502, f"could not reach {cfg['title']} data: {e!r}")
    if not rec:
        raise HTTPException(404, f"no '{rid}' in {cfg['title']}")
    return cfg, rec


def _clean_messages(messages):
    out = []
    for m in messages[-MAX_MESSAGES:]:
        role = "assistant" if m.role == "assistant" else "user"
        content = (m.content or "").strip()[:MAX_CONTENT]
        if content:
            out.append({"role": role, "content": content})
    return out


@app.get("/")
def health():
    return {
        "ok": True,
        "service": "people.ofthepast.org-avatars",
        "model_configured": llm.configured(),
        "model": llm.model_name(),
        "endpoint": llm.base_url(),
        "sites": site_keys(),
    }


@app.get("/sites")
def sites():
    return {k: {"title": get_site(k)["title"], "base_url": get_site(k)["base_url"]} for k in site_keys()}


@app.get("/chat/{site}/{rid}/persona")
def persona(site: str, rid: str):
    cfg, rec = _resolve(site, rid)
    return {
        "site": site,
        "id": rid,
        "name": rec.get("name"),
        "chat_ready": bool(rec.get("chat_ready")),
        "system_prompt": build_persona_prompt(rec, cfg["manner"]),
    }


@app.post("/chat/{site}/{rid}")
def chat(site: str, rid: str, req: ChatRequest):
    cfg, rec = _resolve(site, rid)
    if not rec.get("chat_ready"):
        raise HTTPException(409, f"'{rec.get('name', rid)}' is not documented fully enough for an avatar")
    messages = _clean_messages(req.messages)
    if not messages:
        raise HTTPException(400, "no message to answer")
    system = build_persona_prompt(rec, cfg["manner"])
    reply = llm.complete(system, messages)
    if reply is None:
        raise HTTPException(
            503,
            f"The avatar of {rec.get('name', rid)} is not yet awakened — set "
            "OPENAI_API_KEY to connect the oracle (endpoint and model default to "
            "OpenRouter's free model). The grounding prompt is ready at "
            f"/chat/{site}/{rid}/persona.",
        )
    return {"site": site, "id": rid, "name": rec.get("name"), "reply": reply}
