import hashlib
from datetime import date
from functools import cache

from django.conf import settings

from .models import Post, Profile


@cache
def asset_version():
    """Muda quando o CSS ou o JS mudam, para o navegador não usar a cópia antiga."""
    h = hashlib.sha1()
    for name in ("css/site.css", "js/site.js"):
        h.update((settings.BASE_DIR / "static" / name).read_bytes())
    return h.hexdigest()[:10]


def site(request):
    return {
        "profile": Profile.objects.first(),
        "site_url": settings.SITE_URL,
        "asset_version": asset_version(),
        "year": date.today().year,
        # o menu só mostra "Notas" depois do primeiro post publicado
        "has_posts": Post.objects.filter(status=Post.Status.PUBLISHED).exists(),
    }
