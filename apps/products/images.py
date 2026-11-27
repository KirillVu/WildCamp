"""Оптимизация загружаемых изображений: уменьшение размера, WebP, удаление метаданных."""
import os
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_SIDE = 1600      # длинная сторона не больше 1600 px
QUALITY = 82         # качество WebP


def optimize_image(uploaded, max_side=MAX_SIDE, quality=QUALITY):
    """Возвращает (имя файла, ContentFile) с изображением в WebP или None, если файл не является картинкой."""
    try:
        uploaded.seek(0)
        image = Image.open(uploaded)
        image.load()
    except Exception:
        return None
    image = ImageOps.exif_transpose(image)          # учитываем поворот с камеры и убираем EXIF
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA" if "transparency" in image.info else "RGB")
    image.thumbnail((max_side, max_side), Image.LANCZOS)
    buffer = BytesIO()
    image.save(buffer, "WEBP", quality=quality, method=6)
    base = os.path.splitext(os.path.basename(uploaded.name))[0]
    return f"{base}.webp", ContentFile(buffer.getvalue())


def optimize_field(instance, field_name):
    """Оптимизирует только что загруженный файл поля модели (вызывается из save())."""
    field = getattr(instance, field_name)
    if not field or getattr(field, "_committed", True):
        return
    result = optimize_image(field.file if hasattr(field, "file") else field)
    if result:
        name, content = result
        field.save(name, content, save=False)
