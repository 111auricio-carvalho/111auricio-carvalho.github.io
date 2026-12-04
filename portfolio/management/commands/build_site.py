"""Gera o site estático em _site/ a partir de content/portfolio.json.

Usa um banco SQLite temporário, então o db.sqlite3 de edição não é tocado.
É o mesmo comando que o GitHub Actions roda para publicar.

    python manage.py build_site            # gera _site/
    python manage.py build_site --from-db  # usa o db.sqlite3 local (sem exportar antes)
"""

import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connections


class Command(BaseCommand):
    help = "Gera o HTML estático do portfólio em _site/."

    def add_arguments(self, parser):
        parser.add_argument("--output", default=str(settings.BASE_DIR / "_site"))
        parser.add_argument("--from-db", action="store_true",
                            help="Usa o banco atual em vez de content/portfolio.json.")

    def handle(self, *args, **opts):
        output = Path(opts["output"])
        if opts["from_db"]:
            self._build(output)
            return

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            connections.close_all()
            connections["default"].settings_dict["NAME"] = str(Path(tmp) / "build.sqlite3")
            call_command("migrate", verbosity=0)
            call_command("loaddata", str(settings.CONTENT_FIXTURE), verbosity=0)
            self._build(output)
            connections.close_all()

    def _build(self, output):
        call_command("distill", "generate", output_directory=str(output), force=True, collectstatic=True,
                     quiet=True, verbosity=0)
        # O admin não é publicado: seus arquivos estáticos também não.
        shutil.rmtree(output / "static" / "admin", ignore_errors=True)
        # O GitHub Pages não deve processar o site com Jekyll.
        (output / ".nojekyll").write_text("")
        pages = sum(1 for _ in output.rglob("*.html"))
        self.stdout.write(self.style.SUCCESS(f"Site gerado em {output} ({pages} páginas HTML)."))
