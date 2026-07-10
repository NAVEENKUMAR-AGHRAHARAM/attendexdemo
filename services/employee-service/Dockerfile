FROM python:3.11-slim

WORKDIR /app

# System dependencies for psycopg2, geoalchemy2
RUN apt-get update && apt-get install -y \
    libpq-dev gcc g++ \
    libgeos-dev libproj-dev gdal-bin \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared library
COPY ../../shared /app/shared

# Copy service code
COPY . .

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "2"]
