FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN addgroup --system django && adduser --system --ingroup django django
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=django:django . .
USER django
EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
