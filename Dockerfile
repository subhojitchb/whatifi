FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY engine ./engine
COPY api ./api
RUN pip install --no-cache-dir ".[api]" && useradd --create-home app && mkdir /data && chown app /data
USER app
WORKDIR /data
ENV PORT=8000
CMD ["sh", "-c", "exec uvicorn api.app:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
