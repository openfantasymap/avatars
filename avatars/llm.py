"""The model call — OpenAI SDK, endpoint and model both from the environment.

Nothing is baked in: the API key, the base URL (so any OpenAI-compatible
endpoint works), and the model name all come from env. If the key or model is
missing the service stays healthy but `complete()` returns None, which the API
surfaces as a clear 503 — it never fabricates a reply.

  OPENAI_API_KEY   required to answer
  OPENAI_BASE_URL  optional; point at any OpenAI-compatible endpoint
  CHAT_MODEL       required to answer; the model id to call
"""

import os

try:
    from openai import OpenAI
except Exception:                # SDK absent (e.g. import-time tooling) — stay importable
    OpenAI = None


def model_name():
    return os.environ.get("CHAT_MODEL")


def configured():
    return bool(OpenAI and os.environ.get("OPENAI_API_KEY") and model_name())


def _client():
    if not (OpenAI and os.environ.get("OPENAI_API_KEY")):
        return None
    base = os.environ.get("OPENAI_BASE_URL")
    kwargs = {"api_key": os.environ["OPENAI_API_KEY"]}
    if base:
        kwargs["base_url"] = base
    return OpenAI(**kwargs)


def complete(system, messages, max_tokens=400, temperature=0.7):
    """Return the assistant's reply text, or None if the service isn't configured."""
    client = _client()
    model = model_name()
    if client is None or not model:
        return None
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": system}] + messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return resp.choices[0].message.content
