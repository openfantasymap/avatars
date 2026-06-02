"""Vercel Python entrypoint.

Vercel's @vercel/python runtime serves the module-level ASGI `app`. `vercel.json`
rewrites every path here, and the ASGI app does its own routing. Locally the same
app is served directly by uvicorn (see the Dockerfile) — this shim is only for
Vercel.
"""

from avatars.main import app  # noqa: F401
