FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY . .

RUN uv sync --all-packages --dev

CMD ["uv", "run", "uvicorn", "gym_orchestrator.main:app", "--host", "0.0.0.0", "--port", "8000"]

