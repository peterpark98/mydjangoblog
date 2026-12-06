import os
from io import BytesIO
from PIL import Image, ImageOps
from django.core.files.base import ContentFile


def normalize_to_rgb(image: Image.Image) -> Image.Image:
    """
    修正 EXIF 旋转方向，并将任意颜色模式（含 RGBA、LA、P 调色板、CMYK 等）安全转换为 RGB。
    """
    image = ImageOps.exif_transpose(image)

    if image.mode == 'P':
        image = image.convert('RGBA')

    if image.mode in ('RGBA', 'LA'):
        background = Image.new('RGB', image.size, (255, 255, 255))
        alpha_channel = image.getchannel('A')
        background.paste(image.convert('RGB'), mask=alpha_channel)
        return background

    if image.mode != 'RGB':
        return image.convert('RGB')

    return image


def compress_image(uploaded_image, target_mb=1, quality=90, min_quality=25, max_dimension=2400):
    """
    压缩上传图片至目标体积（MB）以下并统一输出为安全的 JPEG。
    """
    target_bytes = int(target_mb * 1024 * 1024)
    uploaded_image.seek(0)
    image = Image.open(uploaded_image)
    image = normalize_to_rgb(image)

    if image.width > max_dimension or image.height > max_dimension:
        image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

    safe_basename = os.path.splitext(os.path.basename(getattr(uploaded_image, 'name', 'image')))[0] or 'image'
    new_filename = f"{safe_basename}.jpg"

    buffer = BytesIO()
    current_quality = quality
    while current_quality >= min_quality:
        buffer.seek(0)
        buffer.truncate()
        image.save(buffer, format='JPEG', quality=current_quality, optimize=True)
        if buffer.tell() <= target_bytes:
            break
        current_quality -= 5

    return new_filename, ContentFile(buffer.getvalue())


def ckeditor_image_processing(file, request):
    """CKEditor 5 的图片处理后端。"""
    return compress_image(file)
