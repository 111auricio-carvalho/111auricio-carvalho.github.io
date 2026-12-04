"""Salva o conteúdo do banco em content/portfolio.json (o arquivo versionado).

Só exporta repositórios ligados a projetos publicados: nomes de repos privados
que não aparecem no site não vão para o repositório público do portfólio.
"""

from django.conf import settings
from django.core import serializers
from django.core.management.base import BaseCommand

from portfolio.models import Profile, Project, Repository, TimelineEntry


class Command(BaseCommand):
    help = "Exporta perfil, projetos, linha do tempo e repos usados para content/portfolio.json."

    def handle(self, *args, **opts):
        projects = list(Project.objects.filter(published=True))
        used = Repository.objects.filter(projects__in=projects).distinct()
        objects = [*Profile.objects.all(), *used, *projects, *TimelineEntry.objects.all()]

        path = settings.CONTENT_FIXTURE
        path.parent.mkdir(parents=True, exist_ok=True)
        data = serializers.serialize("json", objects, indent=2, ensure_ascii=False)
        path.write_text(data + "\n", encoding="utf-8")

        hidden = Project.objects.filter(published=False).count()
        self.stdout.write(self.style.SUCCESS(
            f"{path.relative_to(settings.BASE_DIR)}: {len(projects)} projetos, {used.count()} repos"
            + (f" ({hidden} projeto(s) não publicado(s) ficaram de fora)" if hidden else "")
        ))
