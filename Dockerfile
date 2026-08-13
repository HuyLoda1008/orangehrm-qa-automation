# Version-matched to the playwright== pin in requirements.txt -- the image
# already ships Chromium/Firefox/WebKit built for that exact Playwright
# version, so no `playwright install` step is needed inside the container.
FROM mcr.microsoft.com/playwright/python:v1.48.0-jammy

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt

COPY . .

# Defaults point at the public demo -- override at `docker run` time
# (-e ORANGEHRM_BASE_URL=...) for a different environment.
# ORANGEHRM_ADMIN_PASSWORD here is the well-known, publicly-documented
# default login for OrangeHRM's own public demo instance (not a real
# secret) -- the same value config/environments.py already falls back to
# and .env.example already documents in plain text.
ENV ORANGEHRM_BASE_URL=https://opensource-demo.orangehrmlive.com \
    ORANGEHRM_ADMIN_USER=Admin \
    ORANGEHRM_ADMIN_PASSWORD=admin123 \
    HEADLESS=true

CMD ["pytest", "-m", "smoke", "--browser", "chromium"]
