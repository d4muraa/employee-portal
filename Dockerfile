FROM python:3.13.16-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN DEBIAN_FRONTEND=noninteractive apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 10001 appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN python -m pip uninstall --yes pip

COPY --chown=appuser:appuser . .
RUN mkdir -p /app/logs /app/instance \
    && chown appuser:appuser /app/logs /app/instance

USER appuser
EXPOSE 8000
CMD [ "gunicorn", "--bind", "0.0.0.0:8000", "wsgi:app" ]