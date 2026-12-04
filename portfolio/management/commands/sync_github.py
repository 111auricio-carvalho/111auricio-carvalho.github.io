"""Atualiza os metadados dos repositórios a partir da API do GitHub.

Lê só nome, descrição, visibilidade, linguagens, tópicos e datas — nunca código.
O token vem de GITHUB_TOKEN ou, se ausente, de `gh auth token`.

    python manage.py sync_github                  # atualiza os repos já ligados a projetos
    python manage.py sync_github --all            # importa todos os seus repos
    python manage.py sync_github --add Drone RICOH
"""

import json
import os
import shutil
import subprocess
import urllib.request
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from portfolio.models import Profile, Repository

API = "https://api.github.com"


def _token():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token
    if shutil.which("gh"):
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    raise CommandError("Sem token: defina GITHUB_TOKEN ou faça `gh auth login`.")


def _get(url, token):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "portfolio-sync",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def _dt(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


class Command(BaseCommand):
    help = "Sincroniza metadados (não código) dos repositórios do GitHub."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Importa todos os seus repositórios.")
        parser.add_argument("--add", nargs="+", default=[], metavar="REPO",
                            help="Importa estes repositórios além dos já cadastrados.")

    def handle(self, *args, **opts):
        token = _token()
        profile = Profile.objects.first()
        owner = profile.github_user if profile else _get(f"{API}/user", token)["login"]

        if opts["all"]:
            repos, page = [], 1
            while True:
                batch = _get(f"{API}/user/repos?affiliation=owner&per_page=100&page={page}", token)
                repos += batch
                if len(batch) < 100:
                    break
                page += 1
        else:
            names = set(Repository.objects.values_list("name", flat=True)) | set(opts["add"])
            if not names:
                raise CommandError("Nenhum repositório cadastrado. Use --all ou --add NOME.")
            repos = [_get(f"{API}/repos/{owner}/{name}", token) for name in sorted(names)]

        now = timezone.now()
        for data in repos:
            languages = _get(data["languages_url"], token)
            repo, created = Repository.objects.update_or_create(
                name=data["name"],
                defaults={
                    "description": data.get("description") or "",
                    "is_private": data["private"],
                    "html_url": data["html_url"],
                    "homepage": data.get("homepage") or "",
                    "primary_language": data.get("language") or "",
                    "languages": languages,
                    "topics": data.get("topics", []),
                    "created_at": _dt(data.get("created_at")),
                    "pushed_at": _dt(data.get("pushed_at")),
                    "synced_at": now,
                },
            )
            flag = "privado" if repo.is_private else "público"
            self.stdout.write(f"{'+' if created else '~'} {repo.name} ({flag})")
        self.stdout.write(self.style.SUCCESS(f"{len(repos)} repositório(s) sincronizado(s)."))
