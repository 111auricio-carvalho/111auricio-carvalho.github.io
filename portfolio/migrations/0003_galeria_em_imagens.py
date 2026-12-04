"""Converte a galeria antiga (texto "caminho | legenda" por linha) em ProjectImage.

Os arquivos já estão em media/img/projetos/, então só o caminho é copiado.
"""

from django.db import migrations


def forwards(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    ProjectImage = apps.get_model("portfolio", "ProjectImage")
    for project in Project.objects.exclude(gallery=""):
        for order, line in enumerate(l for l in project.gallery.splitlines() if l.strip()):
            path, _, caption = line.partition("|")
            ProjectImage.objects.create(project=project, image=path.strip(),
                                        caption=caption.strip(), order=order)


def backwards(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    for project in Project.objects.all():
        project.gallery = "\n".join(
            f"{img.image.name} | {img.caption}" for img in project.images.order_by("order", "id"))
        project.save(update_fields=["gallery"])


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0002_editor_e_blog")]
    operations = [migrations.RunPython(forwards, backwards)]
