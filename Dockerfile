# Runpod Serverless Endpoint for datagen
# https://github.com/TeichAI/datagen

FROM python:3.11-slim

# Install Node.js 20.x (LTS)
RUN apt-get update && apt-get install -y \
    curl \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install datagen globally
RUN npm install -g @teichai/datagen

# Install Python dependencies for the Runpod handler
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy handler code
COPY handler.py .

# Start the Runpod serverless handler
CMD ["python", "-u", "handler.py"]

