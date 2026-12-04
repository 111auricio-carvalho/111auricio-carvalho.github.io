"""Atualiza os metadados dos repositórios a partir da API do GitHub.

Lê só nome, descrição, visibilidade, linguagens, tópicos e datas — nunca código.
O token vem de GITHUB_READ_TOKEN (.env) ou, se ausente, de `gh auth token`.

    python manage.py sync_github                  # atualiza os repos já cadastrados
    python manage.py sync_github --all            # importa todos os seus repos
    python manage.py sync_github --add Drone RICOH
"""

from django.core.management.base import BaseCommand, CommandError

from portfolio.github_sync import SyncError, sync
from portfolio.models import Repository


class Command(BaseCommand):
    help = "Sincroniza metadados (não código) dos repositórios do GitHub."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Importa todos os seus repositórios.")
        parser.add_argument("--add", nargs="+", default=[], metavar="REPO",
                            help="Importa estes repositórios além dos já cadastrados.")

    def handle(self, *args, **opts):
        names = None
        if not opts["all"]:
            names = set(Repository.objects.values_list("name", flat=True)) | set(opts["add"])
            if not names:
                raise CommandError("Nenhum repositório cadastrado. Use --all ou --add NOME.")
        try:
            results = sync(names, everything=opts["all"])
        except SyncError as e:
            raise CommandError(str(e)) from e
        for repo, created in results:
            flag = "privado" if repo.is_private else "público"
            self.stdout.write(f"{'+' if created else '~'} {repo.name} ({flag})")
        self.stdout.write(self.style.SUCCESS(f"{len(results)} repositório(s) sincronizado(s)."))
