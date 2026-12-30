FROM python:3.11-slim
WORKDIR /app
COPY backend/worker.py /app/worker.py
USER 65534:65534
ENTRYPOINT ["python","/app/worker.py","--container","--port","8080"]
