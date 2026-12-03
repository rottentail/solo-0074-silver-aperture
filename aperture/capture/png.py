from io import BytesIO
import struct
import zlib

import numpy as np
from PIL import Image, UnidentifiedImageError

from aperture.errors import ApertureError
from aperture.limits import MAX_EDGE, MAX_PIXELS, MAX_PNG_BYTES


def load_gray(data):
    if len(data) > MAX_PNG_BYTES:
        raise ApertureError('png-limit', 'PNG 超过 4 MiB。', 413)
    if len(data) < 33 or data[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR':
        raise ApertureError('png-format', '请选择完整的灰度 PNG。')
    width, height, depth, color = struct.unpack('>IIBB', data[16:26])
    if min(width, height) < 1 or max(width, height) > MAX_EDGE or width * height > MAX_PIXELS:
        raise ApertureError('png-size', '图像尺寸超出处理范围。', 413)
    if color != 0 or depth not in (8, 16):
        raise ApertureError('png-mode', '只接受单通道 8 位或 16 位灰度 PNG。')
    try:
        with Image.open(BytesIO(data), formats=['PNG']) as image:
            if 'transparency' in image.info or image.get_format_mimetype() == 'image/apng':
                raise ApertureError('png-mode', '灰度帧不得含透明色或动画。')
            image.verify()
        with Image.open(BytesIO(data), formats=['PNG']) as image:
            pixels = np.array(image, dtype=np.uint8 if depth == 8 else np.uint16)
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, zlib.error) as exc:
        raise ApertureError('png-invalid', '灰度 PNG 的数据不完整或已损坏。') from exc
    return pixels, depth
