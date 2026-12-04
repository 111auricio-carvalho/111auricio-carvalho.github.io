from datetime import date

from django.conf import settings

from .models import Profile


def site(request):
    return {
        "profile": Profile.objects.first(),
        "site_url": settings.SITE_URL,
        "year": date.today().year,
    }
