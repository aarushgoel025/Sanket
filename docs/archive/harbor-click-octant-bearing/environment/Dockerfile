FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    build-essential \
    patch \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

# Clone pallets/click at verified baseline commit (v8.1.7)
RUN git clone https://github.com/pallets/click.git /workspace && \
    cd /workspace && \
    git checkout 2d3a933f04a9803cd58a7f72ad47826d13cf9f3d

# Install click in editable mode with pinned pytest
RUN pip install --no-cache-dir -e . pytest==8.3.4 pytest-json-ctrf==0.1.2
