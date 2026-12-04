"""Exportar o conteúdo publicado e acionar a publicação no GitHub Pages."""

import io
import json
import re
import urllib.error
import urllib.request
import zipfile

from django.conf import settings
from django.core import serializers

from .models import Post, Profile, Project, ProjectImage, Repository, TimelineEntry

MEDIA_REF = re.compile(r"""/media/([^"'\s)<>?#]+)""")


def published_objects():
    """Tudo que vai para o site público. Rascunhos e projetos ocultos ficam de fora."""
    projects = list(Project.objects.filter(published=True))
    posts = list(Post.objects.filter(status=Post.Status.PUBLISHED))
    repos = Repository.objects.filter(projects__in=projects).distinct()
    images = ProjectImage.objects.filter(project__in=projects)
    return [*Profile.objects.all(), *repos, *projects, *images, *posts, *TimelineEntry.objects.all()]


def serialize(objects):
    # Posts publicados podem citar projetos ocultos: essas ligações não vão para o site.
    data = json.loads(serializers.serialize("json", objects))
    public_projects = {o.pk for o in objects if isinstance(o, Project)}
    for item in data:
        if item["model"] == "portfolio.post":
            item["fields"]["projects"] = [pk for pk in item["fields"]["projects"] if pk in public_projects]
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def referenced_media(objects):
    """Arquivos de media/ usados pelo conteúdo publicado."""
    paths = set()
    for obj in objects:
        for field in obj._meta.get_fields():
            if getattr(field, "upload_to", None) is not None:
                f = getattr(obj, field.name)
                if f:
                    paths.add(f.name)
        for attr in ("body",):
            html = getattr(obj, attr, "") or ""
            paths.update(m.group(1) for m in MEDIA_REF.finditer(html))
    root = settings.MEDIA_ROOT.resolve()
    found = []
    for rel in sorted(paths):
        p = (root / rel).resolve()
        if p.is_file() and root in p.parents:   # nunca sai de media/
            found.append((rel, p))
    return found


def build_bundle():
    """ZIP com content/portfolio.json e media/... do conteúdo publicado."""
    objects = published_objects()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("content/portfolio.json", serialize(objects))
        for rel, path in referenced_media(objects):
            zf.write(path, f"media/{rel}")
    return buf.getvalue()


class PublishError(Exception):
    pass


def _github(method, path, token, payload=None):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{settings.GITHUB_REPO}{path}",
        method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "portfolio-editor",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        raise PublishError(f"GitHub respondeu {e.code}: {e.read().decode(errors='replace')[:200]}") from e
    except urllib.error.URLError as e:
        raise PublishError(f"Sem conexão com o GitHub: {e.reason}") from e


def trigger_publish(note=""):
    if not settings.GITHUB_PUBLISH_TOKEN:
        raise PublishError("GITHUB_PUBLISH_TOKEN não está configurado no .env do editor.")
    _github("POST", "/dispatches", settings.GITHUB_PUBLISH_TOKEN,
            {"event_type": "publicar", "client_payload": {"note": note[:100]}})


def recent_runs(limit=5):
    if not settings.GITHUB_PUBLISH_TOKEN:
        return []
    data = _github("GET", f"/actions/workflows/pages.yml/runs?per_page={limit}", settings.GITHUB_PUBLISH_TOKEN)
    return [
        {
            "status": r["status"], "conclusion": r.get("conclusion"), "event": r["event"],
            "created_at": r["created_at"], "url": r["html_url"], "title": r.get("display_title", ""),
        }
        for r in (data or {}).get("workflow_runs", [])
    ]
