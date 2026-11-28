FROM python:3.12-slim
WORKDIR /opt/notifier
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./debren/
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "debren.main", "--options", "/data/options.json"]
