# Internal inference service: Flask API serving the binary and attack-family
# models. Only the PHP backend calls it, over the Compose network.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first, so code changes do not reinstall packages.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# The two model bundles the API loads (scikit-learn 1.9.1 pickles).
COPY model/nslkdd_model.pkl model/nslkdd_family_model.pkl model/
COPY app.py inference.py advisory.py schema.json ./
COPY knowledge/ knowledge/

RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 5000
# Healthy only once the models are loaded and /health answers.
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --retries=6 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3)"]

# gunicorn instead of Flask's development server; one worker keeps a single
# copy of the models in memory, threads handle concurrent requests.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "60", "app:app"]
