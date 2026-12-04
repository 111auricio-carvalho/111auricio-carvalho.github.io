from datetime import date

from django.conf import settings

from .models import Post, Profile


def site(request):
    return {
        "profile": Profile.objects.first(),
        "site_url": settings.SITE_URL,
        "year": date.today().year,
        # o menu só mostra "Notas" depois do primeiro post publicado
        "has_posts": Post.objects.filter(status=Post.Status.PUBLISHED).exists(),
    }
