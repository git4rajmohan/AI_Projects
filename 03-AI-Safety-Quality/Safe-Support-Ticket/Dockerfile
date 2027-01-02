FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py graph.py schema.py ./
COPY production_modules ./production_modules
COPY demo_ui ./demo_ui

EXPOSE 8000
CMD ["python", "main.py"]
