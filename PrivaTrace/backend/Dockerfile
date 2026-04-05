# Use Python 3.10 slim as the base
FROM python:3.10-slim

# Install system dependencies for Tesseract and MarkItDown
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-hin \
    libtesseract-dev \
    poppler-utils \
    gcc \
    python3-dev \
    libmagic1 \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Set the working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download spaCy models for English and Hindi
# en_core_web_sm is sufficient for Presidio NER and 50× smaller than lg
RUN python -m spacy download en_core_web_sm

# Copy the rest of the application
COPY . .

# Expose the API port
EXPOSE 8000

# Start the application
# --no-access-log suppresses uvicorn's own access lines; our HTTP middleware
# in main.py emits structured JSON access logs instead.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
