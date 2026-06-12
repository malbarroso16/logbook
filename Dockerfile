# Stage 1 — builder: install dependencies into a clean layer
FROM python:3.12-slim AS builder
WORKDIR /app
RUN pip install poetry==1.8.3
COPY pyproject.toml poetry.lock ./
RUN poetry config virtualenvs.create false \
    && poetry install --only main --no-interaction --no-ansi

# Stage 2 — runtime: copy app code into a lean image
FROM python:3.12-slim AS runtime
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY . .
RUN mkdir -p /app/reports /app/media
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
