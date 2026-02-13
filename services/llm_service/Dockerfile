FROM python:3.10-slim

WORKDIR /app

# Install system dependencies including CA certificates and curl
RUN apt-get update && apt-get install -y \
    build-essential \
    ca-certificates \
    curl \
    && update-ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the service code
COPY llm_service.py .

# Expose port
EXPOSE 5003

# Run the service
CMD ["python", "llm_service.py"]
