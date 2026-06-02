# Local run/test image. (Vercel deploys via @vercel/python, not this Dockerfile —
# this is for `docker run` smoke tests so no host Python is needed.)
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY avatars ./avatars
COPY api ./api

EXPOSE 8000
CMD ["uvicorn", "avatars.main:app", "--host", "0.0.0.0", "--port", "8000"]
