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
# en_core_web_sm comes from [tool.uv.sources] in pyproject.toml.
RUN uv pip install --system --no-cache "."

# Run as a non-root user.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
# `sh -c` so $PORT (Cloud Run / Railway / Fly all inject this) is honoured at container
# start, falling back to 8000 for plain `docker run` / docker-compose use. `exec` replaces
# the shell with uvicorn (PID 1) so it receives SIGTERM directly from `docker stop` —
# without it, bare shell-form CMD leaves /bin/sh as PID 1 and uvicorn never sees the
# signal, so shutdown only happens via SIGKILL after the grace period.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
