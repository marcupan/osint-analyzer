FROM python:3.12-slim

# System libs for lxml / pdfplumber.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libxml2-dev libxslt1-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN pip install --no-cache-dir uv

# Copy the package before installing so the hatchling build can find `app/`.
# Install prod deps only (not the `[dev]` extra).
COPY pyproject.toml ./
COPY app ./app
RUN uv pip install --system --no-cache "." \
    && python -m spacy download en_core_web_sm

# Run as a non-root user.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
