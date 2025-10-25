# Use Python 3.11 slim image as base
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies for I2C
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    i2c-tools \
    libi2c-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy only the requirements first (for better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY lcd1602.py .
COPY lcd_api.py .

# Expose the FastAPI port
EXPOSE 8000

# Run the FastAPI application
CMD ["uvicorn", "lcd_api:app", "--host", "0.0.0.0", "--port", "8000"]
