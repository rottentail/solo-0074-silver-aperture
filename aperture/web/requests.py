import base64
import binascii
import json

from aperture.errors import ApertureError
from aperture.limits import MAX_BODY_BYTES


def read(handler):
    if handler.headers.get_content_type() != 'application/json':
        raise ApertureError('content-type', '请求应使用 application/json。', 415)
    try:
        length = int(handler.headers.get('Content-Length', '0'))
    except ValueError as exc:
        raise ApertureError('body-length', '请求长度不合法。') from exc
    if not 0 < length <= MAX_BODY_BYTES:
        raise ApertureError('body-length', '请求为空或超过 12 MiB。', 413)
    try:
        raw = handler.rfile.read(length)
        if len(raw) != length:
            raise ApertureError('body-length', '请求实际长度与声明不符。')
        data = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ApertureError('body-json', '请求无法解析为 JSON。') from exc
    if not isinstance(data, dict):
        raise ApertureError('body-object', '请求主体须是 JSON 对象。')
    return data


def binary(data):
    field = data.get('content')
    if not isinstance(field, str):
        raise ApertureError('binary-field', '缺少文件内容。')
    try:
        return base64.b64decode(field, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ApertureError('binary-field', '文件内容无法从 Base64 解码。') from exc
