from io import BytesIO
import zipfile

from aperture.capture.encode import png_bytes
from aperture.digest import json_bytes, sha256
from aperture.presentation.stats import summarize
from aperture.processing import planes
from aperture.processing.window import Window

PIXELS = 'corrected.png'
STATUS = 'status.png'
MANIFEST = 'aperture.json'
FORMAT = 'silver-aperture/crop-1'


def export(store, data):
    record, values, codes = planes.read(store, data.get('result'))
    area = Window.read(data.get('window'), record['key'])
    crop, mask = area.crop(values), area.crop(codes)
    content = {PIXELS: png_bytes(crop), STATUS: png_bytes(mask)}
    manifest = {'format': FORMAT, 'result': record, 'window': area.coordinates(),
                'metrics': summarize(crop, mask), 'files': {name: sha256(blob) for name, blob in content.items()}}
    with BytesIO() as stream:
        with zipfile.ZipFile(stream, 'w') as archive:
            for name, payload in {MANIFEST: json_bytes(manifest), **content}.items():
                archive.writestr(zipfile.ZipInfo(name), payload)
        return stream.getvalue()
