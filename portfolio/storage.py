"""Imagens enviadas: reduzidas ao salvar e guardadas em media/."""

import io
import os

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.utils.text import get_valid_filename, slugify
from PIL import Image, ImageOps

RESIZABLE = {".jpg", ".jpeg", ".png", ".webp"}


def shrink_image(content, name):
    """Devolve (nome, conteúdo) com a imagem reduzida ao lado máximo configurado.

    Mantém o arquivo original se não for imagem ou se já for pequena o bastante.
    """
    ext = os.path.splitext(name)[1].lower()
    if ext not in RESIZABLE:
        return name, content
    try:
        content.seek(0)
        img = ImageOps.exif_transpose(Image.open(content))
    except Exception:
        content.seek(0)
        return name, content
    limit = settings.IMAGE_MAX_SIDE
    if max(img.size) <= limit and ext != ".png":
        content.seek(0)
        return name, content
    img.thumbnail((limit, limit))
    buf = io.BytesIO()
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    if ext == ".png" and has_alpha:
        img.save(buf, "PNG", optimize=True)
    else:
        # PNG sem transparência (capturas, fotos) vira JPEG, que é bem menor.
        name = os.path.splitext(name)[0] + ".jpg"
        img.convert("RGB").save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    return name, ContentFile(buf.getvalue())


def clean_name(name):
    base, ext = os.path.splitext(os.path.basename(name))
    return get_valid_filename(f"{slugify(base)[:60] or 'imagem'}{ext.lower()}")


class EditorUploadStorage(FileSystemStorage):
    """Imagens coladas no editor de texto: media/editor/."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("location", settings.MEDIA_ROOT / "editor")
        kwargs.setdefault("base_url", settings.MEDIA_URL + "editor/")
        super().__init__(*args, **kwargs)

    def _save(self, name, content):
        name, content = shrink_image(content, clean_name(name))
        return super()._save(name, content)


class ResizingStorage(FileSystemStorage):
    """Armazenamento padrão dos campos de imagem (capa, galeria, foto)."""

    def _save(self, name, content):
        folder = os.path.dirname(name)
        new_name, content = shrink_image(content, clean_name(name))
        return super()._save(os.path.join(folder, new_name), content)
