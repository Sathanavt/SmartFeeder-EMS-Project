FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source, data, and static files
COPY . .

# Set dynamic PORT environment variable (default 8000)
ENV PORT=8000
EXPOSE 8000

CMD ["python", "server.py"]
