# Container image for A.I.M.S (Streamlit chat agent).
#
# Build from the repo root (the "." at the end is the build context), for the
# DS2 cluster's CPU type (linux/amd64), with a real tag (never "latest"):
#   docker buildx build --platform linux/amd64 -f docker/Dockerfile -t aims:0.1.0 --load .
# Run locally with your .env (secrets are passed in at run time, never baked in):
#   docker run --rm -p 8501:8501 --env-file .env aims:0.1.0
# Export for the Marketplace (same name and tag as helm/aims/templates/aimscomponent1.yaml):
#   docker save -o aims.tar aims:0.1.0

# Small official Python 3.12 image.
FROM python:3.12-slim

# No .pyc files, log output straight away, no pip cache, Streamlit without
# the "share your email" prompt and usage stats.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

# Install packages first, so Docker can reuse this layer when only code changes.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy only the Python files and static assets. This keeps .env (your keys), .git and .venv out
# of the image on purpose: secrets come in as environment variables at run time.
COPY *.py ./
COPY assets/ ./assets/

# Run as a normal user, not root.
RUN useradd --create-home --uid 1000 aims && chown -R aims:aims /app
USER aims

EXPOSE 8501

# Streamlit has a built-in health page; this lets Docker tell if the app is up.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
