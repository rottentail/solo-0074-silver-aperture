from io import BytesIO

from PIL import Image


def png_bytes(pixels):
    with BytesIO() as target:
        Image.fromarray(pixels).save(target, format='PNG')
        return target.getvalue()
