FROM python:3.11-slim

RUN addgroup --system logstream && adduser --system --ingroup logstream logstream

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

RUN chown -R logstream:logstream /app
USER logstream

EXPOSE 8080
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]