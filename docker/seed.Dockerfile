FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements-dev.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY data ./data
COPY scripts/seed.py ./scripts/seed.py
CMD ["python", "scripts/seed.py"]
