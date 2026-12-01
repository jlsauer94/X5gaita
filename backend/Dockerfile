FROM python:3.12.12-slim
WORKDIR /app
COPY backend/requirements.lock /app/backend/requirements.lock
RUN pip install --no-cache-dir -r /app/backend/requirements.lock
COPY backend /app/backend
RUN pip install --no-deps --no-build-isolation -e /app/backend
RUN useradd --create-home nqs && chown -R nqs:nqs /app
USER nqs
EXPOSE 8000
CMD ["uvicorn", "nqs_plus_dota_stats.main:app", "--host", "0.0.0.0", "--port", "8000"]
