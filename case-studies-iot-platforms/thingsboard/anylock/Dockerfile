FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY provision.py simulator.py anylock_dashboard.json ./
ENV PYTHONUNBUFFERED=1
# provision is idempotent: safe to run on every start, then simulate forever
CMD ["sh", "-c", "python provision.py && python simulator.py"]
