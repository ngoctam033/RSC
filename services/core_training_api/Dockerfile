FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy only this service's code into the container
COPY . ./services/core_training_api/

# Ensure the parent directory is a package
RUN touch ./services/__init__.py

ENV PYTHONPATH="/app"
