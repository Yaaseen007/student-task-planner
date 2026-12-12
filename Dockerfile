# Use an official lightweight Python 3.11 base image
FROM python:3.11-slim

# Prevent .pyc files and ensure logs appear immediately in container output
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Set the working directory inside the container
WORKDIR /app

# Install Python dependencies first so Docker caches this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code into the container
COPY . .

# Expose port 5000 where Flask listens
EXPOSE 5000

# Start the Flask app (app.py binds to 0.0.0.0:5000)
CMD ["python", "app.py"]
