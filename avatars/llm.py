"""The model call — OpenAI SDK, pointed at OpenRouter by default.

Defaults target OpenRouter's free model, so the only thing you must supply is a
key; the endpoint and model are still fully overridable via env (any
OpenAI-compatible endpoint works). If the key is missing the service stays
healthy but `complete()` returns None, which the API surfaces as a clear 503 —
it never fabricates a reply.

  OPENAI_API_KEY   required to answer (an OpenRouter key by default)
  OPENAI_BASE_URL  optional; defaults to https://openrouter.ai/api/v1
  CHAT_MODEL       optional; defaults to openrouter/free
  OPENAI_HTTP_REFERER / OPENAI_X_TITLE  optional OpenRouter attribution headers
"""

import os

try:
    from openai import OpenAI
except Exception:                # SDK absent (e.g. import-time tooling) — stay importable
    OpenAI = None

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openrouter/free"
DEFAULT_REFERER = "https://people.ofthepast.org"
DEFAULT_TITLE = "people.ofthepast.org avatars"


def base_url():
    return os.environ.get("OPENAI_BASE_URL") or DEFAULT_BASE_URL


def model_name():
    return os.environ.get("CHAT_MODEL") or DEFAULT_MODEL


def configured():
    # Endpoint and model now default to OpenRouter's free model, so a key is all
    # that's needed to answer.
    return bool(OpenAI and os.environ.get("OPENAI_API_KEY"))


def _client():
    key = os.environ.get("OPENAI_API_KEY")
    if not (OpenAI and key):
        return None
    return OpenAI(
        api_key=key,
        base_url=base_url(),
        default_headers={
            "HTTP-Referer": os.environ.get("OPENAI_HTTP_REFERER", DEFAULT_REFERER),
            "X-Title": os.environ.get("OPENAI_X_TITLE", DEFAULT_TITLE),
        },
    )


def complete(system, messages, max_tokens=400, temperature=0.7):
    """Return the assistant's reply text, or None if no key is configured."""
    client = _client()
    if client is None:
        return None
    resp = client.chat.completions.create(
        model=model_name(),
        messages=[{"role": "system", "content": system}] + messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return resp.choices[0].message.content
