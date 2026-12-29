"""Configuración común a todos los entornos."""

from pathlib import Path

from django.utils.csp import CSP

from config import env
from config.reglas import Reglas

BASE_DIR = Path(__file__).resolve().parents[2]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.sitemaps",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "apps.cuentas",
    "apps.clinica",
    "apps.citas",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "config.cabeceras.cabeceras",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csp",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.clinica.contexto.clinica",
            ],
        },
    },
]

AUTH_USER_MODEL = "cuentas.Persona"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
LOGIN_URL = "cuentas:entrar"
LOGIN_REDIRECT_URL = "cuentas:inicio"
LOGOUT_REDIRECT_URL = "clinica:inicio"

LANGUAGE_CODE = "es-ni"
TIME_ZONE = "America/Managua"
USE_I18N = True
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
VITE_MANIFEST = BASE_DIR / "static" / "dist" / ".vite" / "manifest.json"
# Fotos y videos que se suben desde el panel.
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Vite ya pone un hash en cada nombre: esos archivos pueden guardarse en caché para siempre.
WHITENOISE_IMMUTABLE_FILE_TEST = r"^/static/(dist/assets/.+|.+\.[0-9a-f]{12}\..+)$"

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
TASKS = {"default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"}}

SECURE_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF, "data:", "blob:"],
    "font-src": [CSP.SELF],
    "media-src": [CSP.SELF],
    "connect-src": [CSP.SELF],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.SELF],
    "form-action": [CSP.SELF, "https://checkout.stripe.com"],
    "frame-ancestors": [CSP.NONE],
}
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_SAMESITE = "Lax"

DEFAULT_FROM_EMAIL = env.text("DEFAULT_FROM_EMAIL", "AcustikDent <citas@acustikdent.example>")
# Dirección pública del sitio: los correos la necesitan para enlazar cada cita.
SITE_URL = env.text("SITE_URL", "http://localhost:5590").rstrip("/")

# --- La clínica --------------------------------------------------------------------------------

REGLAS = Reglas()
# Mientras esté activo, el sitio avisa que la clínica es inventada.
DEMO = env.flag("ACUSTIKDENT_DEMO", True)
# Cuántos proxies propios hay delante. Con 0 se ignora X-Forwarded-For, que cualquiera falsifica.
TRUSTED_PROXIES = env.number("TRUSTED_PROXIES", 0)
# Sin estas claves no hay cobro en línea: la cita se paga en la clínica.
STRIPE_SECRET_KEY = env.text("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = env.text("STRIPE_WEBHOOK_SECRET", "")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
