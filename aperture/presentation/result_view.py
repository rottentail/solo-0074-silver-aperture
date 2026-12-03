import base64

from aperture.capture import frames
from aperture.capture.encode import png_bytes
from aperture.errors import ApertureError
from aperture.processing import planes
from aperture.processing.window import Window
from aperture.presentation import comparison, preview, profile_line


def image_url(rgb):
    return 'data:image/png;base64,' + base64.b64encode(png_bytes(rgb)).decode('ascii')


def view(store, data):
    result, values, codes = planes.read(store, data.get('result'))
    area = Window.read(data.get('window'), result['key'])
    black, white = preview.levels(data, result['key']['depth'])
    raw = frames.pixels(store, frames.get(store, result['scan'], 'scan'))
    overlay = data.get('overlay', True)
    if type(overlay) is not bool:
        raise ApertureError('overlay-type', '异常叠层开关须为布尔值。')
    original, corrected, status = [area.crop(plane) for plane in (raw, values, codes)]
    return {'window': area.coordinates(), 'metrics': preview.measure(corrected, status, black, white),
            'original': image_url(preview.display(original, black, white)),
            'corrected': image_url(preview.display(corrected, black, white, status if overlay else None))}


def line(store, data):
    result, values, codes = planes.read(store, data.get('result'))
    area = Window.read(data.get('window'), result['key'])
    raw = frames.pixels(store, frames.get(store, result['scan'], 'scan'))
    return profile_line.samples(raw, values, codes, area, data)


def compare(store, data):
    left, left_values, left_codes = planes.read(store, data.get('left'))
    right, right_values, right_codes = planes.read(store, data.get('right'))
    comparison.require_same_scan(left, right)
    area = Window.read(data.get('window'), left['key'])
    stats, image = comparison.difference(*map(area.crop, (left_values, left_codes, right_values, right_codes)))
    return {'window': area.coordinates(), 'metrics': stats, 'difference': image_url(image)}
