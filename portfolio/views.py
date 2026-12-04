from collections import OrderedDict

from django.shortcuts import get_object_or_404, render

from .models import IGNORED_LANGUAGES, Project, TimelineEntry, language_shares


def _published():
    return Project.objects.filter(published=True).prefetch_related("repositories")


def home(request):
    projects = list(_published())
    featured = [p for p in projects if p.featured]
    others = [p for p in projects if not p.featured]

    all_repos = {r.pk: r for p in projects for r in p.repos()}
    languages = {}
    for repo in all_repos.values():
        for lang, size in repo.languages.items():
            languages[lang] = languages.get(lang, 0) + size

    timeline = OrderedDict()
    for entry in TimelineEntry.objects.all():
        timeline.setdefault(entry.get_kind_display(), []).append(entry)

    return render(request, "portfolio/home.html", {
        "planets": _planets(featured, others),
        "featured": featured,
        "others": others,
        "categories": sorted({(p.category, p.get_category_display()) for p in projects}),
        "timeline": timeline,
        "stats": {
            "projects": len(projects),
            "repos": len(all_repos),
            "private": sum(1 for r in all_repos.values() if r.is_private),
            "languages": len(set(languages) - IGNORED_LANGUAGES),
        },
        "language_mix": language_shares(languages, limit=8),
    })


def _planets(featured, others):
    """Distribui os projetos em 3 órbitas: destaques nas duas internas, o resto na externa."""
    rings = [[], [], []]
    for i, p in enumerate(featured):
        rings[i % 2].append(p)
    rings[2].extend(others)
    planets = []
    for orbit, ring in enumerate(rings):
        for j, p in enumerate(ring):
            # ângulos espalhados por igual, com um deslocamento por órbita
            angle = (360 * j / len(ring) + orbit * 47) % 360
            planets.append({"project": p, "orbit": orbit, "angle": round(angle, 1)})
    return planets


def project_detail(request, slug):
    project = get_object_or_404(_published(), slug=slug)
    projects = list(_published())
    idx = projects.index(project)
    return render(request, "portfolio/project_detail.html", {
        "project": project,
        "prev": projects[idx - 1] if idx > 0 else None,
        "next": projects[idx + 1] if idx + 1 < len(projects) else None,
    })


def not_found(request, exception=None):
    return render(request, "404.html", status=404)


def not_found_page(request):
    """Gera 404.html no build estático (o GitHub Pages serve esse arquivo)."""
    return not_found(request)


def project_slugs():
    for slug in Project.objects.filter(published=True).values_list("slug", flat=True):
        yield {"slug": slug}
