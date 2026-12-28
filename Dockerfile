# Interfaz: TypeScript, shaders y estilos.
FROM node:24-slim AS interfaz
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY tsconfig.json vite.config.ts ./
COPY frontend frontend
RUN npm run build

# El sitio: Django con Gunicorn.
FROM python:3.14-slim AS sitio
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DJANGO_SETTINGS_MODULE=config.settings.prod
RUN useradd --system --create-home acustikdent
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=interfaz /app/static/dist static/dist
# Valores de relleno: collectstatic necesita la configuración, no la base de datos.
RUN SECRET_KEY=construccion ALLOWED_HOSTS=localhost DATABASE_URL=sqlite:///:memory: \
    python manage.py collectstatic --noinput \
    && mkdir media && chown acustikdent media
USER acustikdent
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=4s --start-period=20s CMD ["python", "scripts/salud.py"]
CMD ["gunicorn", "config.wsgi", "--bind=0.0.0.0:8000", "--workers=3", "--threads=4", "--access-logfile=-"]

# La puerta de entrada: Nginx entrega fotos y videos, y pasa lo demás a Django.
FROM nginxinc/nginx-unprivileged:stable-alpine AS puerta
COPY docker/nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=sitio /app/staticfiles /srv/static
HEALTHCHECK --interval=15s --timeout=4s --start-period=10s CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/nginx"]
