FROM python:3.13-slim
RUN pip install uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY scripts/ ./scripts/
COPY main.py .
CMD ["uv", "run", "python", "main.py"]