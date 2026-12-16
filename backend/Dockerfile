FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m app && mkdir -p /data/private && chown -R app:app /data
COPY . .
USER app
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
