# ─────────────────────────────────────────────────────────────
# Base image with just Python 3.10 and slim Debian
# ─────────────────────────────────────────────────────────────
FROM python:3.10-slim

# ─────────────────────────────────────────────────────────────
# Project setup
# ─────────────────────────────────────────────────────────────
WORKDIR /app

# Install Python deps first (for better layer‑caching)
COPY requirements.txt .
RUN pip install --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

# ─────────────────────────────────────────────────────────────
# Install Playwright Chromium + its libs in one go
# (this pulls only the deps Playwright needs; no extra apt list)
# ─────────────────────────────────────────────────────────────
RUN python -m playwright install --with-deps chromium

# ─────────────────────────────────────────────────────────────
# Copy the rest of your source
# ─────────────────────────────────────────────────────────────
COPY . .

# ─────────────────────────────────────────────────────────────
# Entrypoint
# ─────────────────────────────────────────────────────────────
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
