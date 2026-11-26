FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY cinema ./cinema
COPY scripts ./scripts
COPY tests ./tests
COPY docs ./docs
COPY README.md docker-compose.yml ./
COPY artifacts/entrega-2 ./artifacts/entrega-2
CMD ["python", "-m", "cinema"]
