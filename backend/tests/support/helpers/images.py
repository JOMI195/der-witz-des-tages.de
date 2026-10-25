import io

from PIL import Image


def image_bytes(fmt="JPEG", size=(20, 10), color=(200, 30, 30)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format=fmt)
    return buffer.getvalue()
