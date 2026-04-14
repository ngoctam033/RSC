FROM python:3.12-slim

WORKDIR /app

# Install system dependencies if you need to use pyodbc and mssql
# RUN apt-get update && apt-get install -y \
#     unixodbc unixodbc-dev curl gnupg2 build-essential \
#     && curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add - \
#     && curl https://packages.microsoft.com/config/debian/11/prod.list > /etc/apt/sources.list.d/mssql-release.list \
#     && apt-get update \
#     && ACCEPT_EULA=Y apt-get install -y msodbcsql17 mssql-tools \
#     && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Adjust PYTHONPATH so services can import correctly
ENV PYTHONPATH="${PYTHONPATH}:/app"
