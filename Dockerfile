FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -m campaign && mkdir /app/data && chown campaign:campaign /app/data
COPY app ./app
USER campaign
ENV DB_PATH=/app/data/campaign.db
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
