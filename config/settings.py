"""Configuração do portfólio.

Três jeitos de rodar o mesmo código:
- local (padrão): runserver com DEBUG, admin liberado;
- editor online (EDITOR_MODE=1, no PythonAnywhere): tudo exige login, DEBUG desligado;
- build estático (manage.py build_site): o GitHub Actions gera o HTML do site público.

Valores secretos vêm de variáveis de ambiente ou do arquivo .env (nunca versionado).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.environ.get(name, "1" if default else "0").strip().lower() in {"1", "true", "yes", "sim"}


EDITOR_MODE = env_bool("EDITOR_MODE")
DEBUG = env_bool("DJANGO_DEBUG", default=not EDITOR_MODE)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if EDITOR_MODE:
        raise RuntimeError("Defina DJANGO_SECRET_KEY no .env do editor.")
    SECRET_KEY = "dev-only-portfolio-key-nao-usar-em-servidor"

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"] + [
    h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()
]
CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS if "." in h and not h[0].isdigit()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_ckeditor_5",
    "django_distill",
    "portfolio",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if EDITOR_MODE:
    # No editor online, nenhuma página abre sem login (o site público é o do GitHub Pages).
    MIDDLEWARE.append("django.contrib.auth.middleware.LoginRequiredMiddleware")
    LOGIN_URL = "admin:login"
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SESSION_COOKIE_AGE = 60 * 60 * 24 * 14

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],   # sobrescreve telas do admin
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "portfolio.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Araguaina"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
# Imagens enviadas pelo editor. No repositório fica só o que já foi publicado.
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "portfolio.storage.ResizingStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024
# Lado maior das imagens enviadas (fotos de celular são reduzidas ao salvar).
IMAGE_MAX_SIDE = 2000

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Conteúdo publicado e versionado (o editor exporta, o Actions gera o site a partir dele).
CONTENT_FIXTURE = BASE_DIR / "content" / "portfolio.json"
SITE_URL = os.environ.get("SITE_URL", "https://111auricio-carvalho.github.io")

# Publicação a partir do editor
GITHUB_REPO = os.environ.get("GITHUB_REPO", "111auricio-carvalho/111auricio-carvalho.github.io")
GITHUB_PUBLISH_TOKEN = os.environ.get("GITHUB_PUBLISH_TOKEN", "")   # só este repositório
GITHUB_READ_TOKEN = os.environ.get("GITHUB_READ_TOKEN", "")         # metadados dos repos
EXPORT_TOKEN = os.environ.get("EXPORT_TOKEN", "")                   # o Actions usa para baixar o conteúdo

# Editor de texto (CKEditor 5)
CKEDITOR_5_FILE_STORAGE = "portfolio.storage.EditorUploadStorage"
CKEDITOR_5_FILE_UPLOAD_PERMISSION = "staff"
CKEDITOR_5_USER_LANGUAGE = True
CKEDITOR_5_CUSTOM_CSS = "css/editor.css"
CKEDITOR_5_CONFIGS = {
    "default": {
        "language": "pt-br",
        "toolbar": {
            "items": [
                "heading", "|", "bold", "italic", "link", "|",
                "bulletedList", "numberedList", "blockQuote", "|",
                "imageUpload", "insertTable", "mediaEmbed", "codeBlock", "horizontalLine", "|",
                "undo", "redo", "sourceEditing",
            ],
            "shouldNotGroupWhenFull": True,
        },
        "heading": {
            "options": [
                {"model": "paragraph", "title": "Parágrafo", "class": "ck-heading_paragraph"},
                {"model": "heading2", "view": "h2", "title": "Título", "class": "ck-heading_heading2"},
                {"model": "heading3", "view": "h3", "title": "Subtítulo", "class": "ck-heading_heading3"},
            ]
        },
        "image": {
            "toolbar": [
                "imageTextAlternative", "toggleImageCaption", "|",
                "imageStyle:alignLeft", "imageStyle:alignCenter", "imageStyle:alignRight", "|",
                "resizeImage",
            ],
            "styles": ["alignLeft", "alignCenter", "alignRight"],
        },
        "table": {"contentToolbar": ["tableColumn", "tableRow", "mergeTableCells", "toggleTableCaption"]},
        "codeBlock": {
            "languages": [
                {"language": "plaintext", "label": "Texto"},
                {"language": "python", "label": "Python"},
                {"language": "c", "label": "C"},
                {"language": "cpp", "label": "C++"},
                {"language": "javascript", "label": "JavaScript"},
                {"language": "bash", "label": "Shell"},
            ]
        },
        "mediaEmbed": {"previewsInData": True},
    },
}
