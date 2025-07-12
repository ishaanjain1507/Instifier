FROM python:3.10-slim

# Install OS dependencies and cleanup
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl wget gnupg unzip \
    libnss3 libxss1 libasound2 libatk1.0-0 libatk-bridge2.0-0 \
    libgtk-3-0 libgbm-dev libdrm2 libx11-xcb1 libxcb-dri3-0 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Install only Chromium
RUN playwright install --with-deps chromium

# Optional: Precompile .py files
RUN python -m compileall .

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]