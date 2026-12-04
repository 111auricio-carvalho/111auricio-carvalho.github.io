"""Salva o conteúdo publicado em content/portfolio.json (o arquivo versionado).

Só exporta o que vai para o site: projetos publicados, posts publicados e os
repositórios ligados a eles. Rascunhos ficam só no banco do editor.
"""

from django.conf import settings
from django.core.management.base import BaseCommand

from portfolio.publishing import published_objects, serialize


class Command(BaseCommand):
    help = "Exporta o conteúdo publicado para content/portfolio.json."

    def handle(self, *args, **opts):
        objects = published_objects()
        path = settings.CONTENT_FIXTURE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(serialize(objects), encoding="utf-8")
        counts = {}
        for o in objects:
            counts[o._meta.verbose_name_plural] = counts.get(o._meta.verbose_name_plural, 0) + 1
        resumo = ", ".join(f"{n} {k}" for k, n in counts.items())
        self.stdout.write(self.style.SUCCESS(f"{path.relative_to(settings.BASE_DIR)}: {resumo}"))
