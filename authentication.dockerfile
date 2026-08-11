FROM python:3.10-slim

WORKDIR /application

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY authentication/ .

ENTRYPOINT ["python", "app.py"]