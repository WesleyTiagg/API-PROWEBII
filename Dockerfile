FROM python:3.14-slim
WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 3000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn --host 0.0.0.0 --port 3000 app.main:app"]
