FROM python:3.11-slim

RUN addgroup --system publisher && adduser --system --ingroup publisher publisher

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY publisher.py .

RUN chown -R publisher:publisher /app
USER publisher

CMD ["python", "publisher.py"]