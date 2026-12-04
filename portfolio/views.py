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
    featured = [p for p in projects if p.featured]
    others = [p for p in projects if not p.featured]

    timeline = OrderedDict()
    for entry in TimelineEntry.objects.all():
        timeline.setdefault(entry.get_kind_display(), []).append(entry)

    return render(request, "portfolio/home.html", {
        "planets": _planets(featured, others),
        "featured": featured,
        "others": others,
        "posts": _posts(request)[:3],
        "timeline": timeline,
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
