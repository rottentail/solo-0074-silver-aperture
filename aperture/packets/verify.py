from io import BytesIO
import json
import re
import zipfile
import zlib

from aperture.packets.packet import FORMAT, MANIFEST, PIXELS, STATUS
from aperture.digest import json_bytes, sha256
from aperture.errors import ApertureError
from aperture.input import integer, text
from aperture.limits import MAX_EDGE, MAX_PACKET_BYTES, MAX_PIXELS, MAX_PNG_BYTES
from aperture.presentation.stats import summarize
from aperture.processing.planes import validate_pair
from aperture.processing.window import Window


def unpack(payload):
    if len(payload) > MAX_PACKET_BYTES:
        raise ApertureError('packet-limit', '交付包超过 8 MiB。', 413)
    limits = {MANIFEST: 32 * 1024, PIXELS: MAX_PNG_BYTES, STATUS: MAX_PNG_BYTES}
    try:
        with zipfile.ZipFile(BytesIO(payload)) as archive:
            members = archive.infolist()
            if len(members) != len(limits) or {m.filename for m in members} != limits.keys():
                raise ApertureError('packet-members', '交付包必须包含且只包含清单、校正图和状态图。')
            if any(m.file_size > limits[m.filename] or m.flag_bits & 1 or
                   m.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) for m in members):
                raise ApertureError('packet-size', '交付包条目的大小、加密或压缩格式超出允许范围。')
            return {item.filename: archive.read(item) for item in members}
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, EOFError, OSError, zlib.error) as exc:
        raise ApertureError('packet-zip', '交付包不是可读取的 ZIP。') from exc


def open_manifest(raw):
    try:
        return json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ApertureError('packet-manifest', '交付包的清单无法解析。') from exc


def verify(payload):
    files = unpack(payload)
    manifest = open_manifest(files.pop(MANIFEST))
    if not isinstance(manifest, dict) or manifest.get('format') != FORMAT:
        raise ApertureError('packet-version', '无法识别交付包版本。')
    if manifest.get('files') != {name: sha256(blob) for name, blob in files.items()}:
        raise ApertureError('packet-digest', '交付包中的 PNG 摘要与清单不符。')
    record = manifest.get('result')
    if not isinstance(record, dict) or not isinstance(record.get('key'), dict):
        raise ApertureError('packet-source', '交付包缺少校正来源。')
    for field, pattern in (('id', 'result-[0-9a-f]{24}'), ('scan', 'frame-[0-9a-f]{24}'),
                           ('profile', 'cal-[0-9a-f]{24}'), ('source_sha256', '[0-9a-f]{64}')):
        if not re.fullmatch(pattern, text(record.get(field), '交付来源')):
            raise ApertureError('packet-source', '交付包来源标识格式不符。')
    key = record['key']
    width = integer(key.get('width'), '原图宽度', 1, MAX_EDGE)
    height = integer(key.get('height'), '原图高度', 1, MAX_EDGE)
    if width * height > MAX_PIXELS or type(key.get('depth')) is not int or key['depth'] not in (8, 16):
        raise ApertureError('packet-source', '交付包的原图尺寸或位深不符。')
    if manifest.get('window') is None:
        raise ApertureError('packet-window', '交付包缺少传感器坐标。')
    area = Window.read(manifest['window'], key)
    values, codes = validate_pair(files[PIXELS], files[STATUS], (area.height, area.width))
    measured = summarize(values, codes)
    try:
        consistent = json_bytes(measured) == json_bytes(manifest.get('metrics'))
    except (ValueError, RecursionError):
        consistent = False
    if not consistent:
        raise ApertureError('packet-metrics', '重新统计的裁区数值与清单不符。')
    return {'verified': True, 'result': record['id'], 'scan': record['scan'], 'profile': record['profile'],
            'window': area.coordinates(), 'metrics': measured}
