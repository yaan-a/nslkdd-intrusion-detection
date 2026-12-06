# Backend image: Flask API serving the binary and attack-family models.
# Build context is the repository root (see compose.yaml) so the image can
# include model/*.pkl; the root .dockerignore limits what is sent.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first, so code changes do not reinstall packages.
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# The two model bundles the API loads (scikit-learn 1.9.1 pickles).
COPY model/nslkdd_model.pkl model/nslkdd_family_model.pkl model/
COPY backend/ backend/

RUN useradd --create-home --uid 10001 appuser
USER appuser

WORKDIR /app/backend
EXPOSE 5000

# gunicorn instead of Flask's development server; one worker keeps a single
# copy of the models in memory, threads handle concurrent requests.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "60", "app:app"]
