FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir .
EXPOSE 8000
VOLUME ["/data"]
CMD ["atillai-crm", "--db", "/data/crm-lite.db", "serve", "--host", "0.0.0.0", "--port", "8000"]
