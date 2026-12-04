"""Metadados dos repositórios do GitHub (nunca o código)."""

import json
import shutil
import subprocess
import urllib.error
import urllib.request
from datetime import datetime

from django.conf import settings
from django.utils import timezone

from .models import Profile, Repository

API = "https://api.github.com"


class SyncError(Exception):
    pass


def token():
    if settings.GITHUB_READ_TOKEN:
        return settings.GITHUB_READ_TOKEN
    if shutil.which("gh"):
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    raise SyncError("Sem token: defina GITHUB_READ_TOKEN no .env ou faça `gh auth login`.")


def _get(url, tok):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {tok}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "portfolio-sync",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise SyncError(f"GitHub respondeu {e.code} para {url}") from e
    except urllib.error.URLError as e:
        raise SyncError(f"Sem conexão com o GitHub: {e.reason}") from e


def _dt(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def _owner(tok):
    profile = Profile.objects.first()
    return profile.github_user if profile else _get(f"{API}/user", tok)["login"]


def fetch(names=None, everything=False):
    """Busca os dados no GitHub. names=None: os repositórios já cadastrados."""
    tok = token()
    if everything:
        repos, page = [], 1
        while True:
            batch = _get(f"{API}/user/repos?affiliation=owner&per_page=100&page={page}", tok)
            repos += batch
            if len(batch) < 100:
                return repos, tok
            page += 1
    owner = _owner(tok)
    if names is None:
        names = Repository.objects.values_list("name", flat=True)
    return [_get(f"{API}/repos/{owner}/{name}", tok) for name in sorted(set(names))], tok


def save(data, tok):
    repo, created = Repository.objects.update_or_create(
        name=data["name"],
        defaults={
            "description": data.get("description") or "",
            "is_private": data["private"],
            "html_url": data["html_url"],
            "homepage": data.get("homepage") or "",
            "primary_language": data.get("language") or "",
            "languages": _get(data["languages_url"], tok),
            "topics": data.get("topics", []),
            "created_at": _dt(data.get("created_at")),
            "pushed_at": _dt(data.get("pushed_at")),
            "synced_at": timezone.now(),
        },
    )
    return repo, created


def sync(names=None, everything=False):
    repos, tok = fetch(names, everything)
    return [save(data, tok) for data in repos]
