# Use a minimal Python base image
FROM public.ecr.aws/docker/library/python:3.12.9-slim

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV PATH="/root/.local/bin:$PATH"
# Avoid hardlink warning on different filesystems
ENV UV_LINK_MODE=copy

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libffi-dev \
    libssl-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv (fast Python package manager)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# Set working directory
WORKDIR /app

# Copy only pyproject.toml for dependency resolution
COPY pyproject.toml /app/

# Install dependencies from pyproject.toml
RUN uv sync --no-install-project --link-mode=copy

# Copy the rest of the project
COPY . .

# Expose port 80 for Streamlit
EXPOSE 8501

# Start Streamlit app using uv to ensure the correct virtual environment
ENTRYPOINT ["uvx", "run", "streamlit", "run", "dev-assistant-client/client.py", "--server.port=8501", "--server.address=0.0.0.0"]