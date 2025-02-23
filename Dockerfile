# Use Python 3.13 slim image as base
FROM python:3.13-rc-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python3 -

# Copy project files
COPY pyproject.toml README.md ./
COPY orstw/ ./orstw/

# Configure Poetry
RUN poetry config virtualenvs.create false

# Install dependencies
RUN poetry install --no-interaction --no-ansi

# Create data directories
RUN mkdir -p data/db

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Volume for persistent data storage
VOLUME ["/app/data"]

# Command to run the application
CMD ["poetry", "run", "python", "-m", "orstw.main"] 