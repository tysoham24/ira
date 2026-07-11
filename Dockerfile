FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml README.md /app/
COPY ira /app/ira
COPY dashboard /app/dashboard
COPY data /app/data
COPY evaluation /app/evaluation

RUN pip install --no-cache-dir -e .

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["uvicorn", "ira.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
