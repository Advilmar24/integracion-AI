# Solo para correr el proyecto completo en local con docker compose.
# En Railway el agente NO usa este archivo (se despliega con agent/railway.json).
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
