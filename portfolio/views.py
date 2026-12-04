import re
from collections import OrderedDict

from django.conf import settings
from django.contrib.syndication.views import Feed
from django.shortcuts import get_object_or_404, render

from .models import Post, Project, TimelineEntry


def _can_preview(request):
    """No editor, quem está logado vê rascunhos e projetos não publicados."""
    return request.user.is_authenticated and request.user.is_staff


def _projects(request=None):
    qs = Project.objects.prefetch_related("repositories", "images")
    return qs if request and _can_preview(request) else qs.filter(published=True)


def _posts(request=None):
    qs = Post.objects.all()
    return qs if request and _can_preview(request) else qs.filter(status=Post.Status.PUBLISHED)


def home(request):
    projects = list(_projects(request))

    timeline = OrderedDict()
    for entry in TimelineEntry.objects.all():
        timeline.setdefault(entry.get_kind_display(), []).append(entry)

    # filtros do índice: só as áreas que têm projeto, na ordem do cadastro
    areas = OrderedDict()
    for p in projects:
        label = p.get_category_display()
        areas.setdefault(p.category, {"key": p.category, "label": label, "count": 0})["count"] += 1

    years = sorted({int(y) for p in projects for y in re.findall(r"\b(?:19|20)\d{2}\b", p.period)})

    return render(request, "portfolio/home.html", {
        "projects": projects,
        "featured": [p for p in projects if p.featured],
        "areas": list(areas.values()),
        "stats": {
            "projects": len(projects),
            "areas": len(areas),
            "since": years[0] if years else None,
            "active": sum(p.status == Project.Status.DEV for p in projects),
        },
        "og_cover": next((p.cover for p in projects if p.cover), None),
        "posts": _posts(request)[:3],
        "timeline": timeline,
    })


def project_detail(request, slug):
    projects = list(_projects(request))
    project = next((p for p in projects if p.slug == slug), None)
    if project is None:
        project = get_object_or_404(Project.objects.none())
    idx = projects.index(project)
    return render(request, "portfolio/project_detail.html", {
        "project": project,
        "posts": _posts(request).filter(projects=project),
        "prev": projects[idx - 1] if idx > 0 else None,
        "next": projects[idx + 1] if idx + 1 < len(projects) else None,
    })


def post_list(request):
    return render(request, "portfolio/post_list.html", {"posts": _posts(request)})


def post_detail(request, slug):
    post = get_object_or_404(_posts(request), slug=slug)
    posts = list(_posts(request))
    idx = posts.index(post)
    return render(request, "portfolio/post_detail.html", {
        "post": post,
        "newer": posts[idx - 1] if idx > 0 else None,
        "older": posts[idx + 1] if idx + 1 < len(posts) else None,
    })


class LatestPostsFeed(Feed):
    title = "Notas"
    description = "Posts novos do portfólio."

    def link(self):
        return settings.SITE_URL + "/notas/"

    def feed_url(self):
        return settings.SITE_URL + "/notas/feed.xml"

    def items(self):
        return _posts()[:20]

    def item_link(self, item):
        return settings.SITE_URL + item.get_absolute_url()

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.summary()

    def item_pubdate(self, item):
        from datetime import datetime, time
        from django.utils import timezone
        return timezone.make_aware(datetime.combine(item.published_at, time(12)))


def not_found(request, exception=None):
    return render(request, "404.html", status=404)


def not_found_page(request):
    """Gera 404.html no build estático (o GitHub Pages serve esse arquivo)."""
    return not_found(request)


def project_slugs():
    for slug in Project.objects.filter(published=True).values_list("slug", flat=True):
        yield {"slug": slug}


def post_slugs():
    for slug in Post.objects.filter(status=Post.Status.PUBLISHED).values_list("slug", flat=True):
        yield {"slug": slug}
