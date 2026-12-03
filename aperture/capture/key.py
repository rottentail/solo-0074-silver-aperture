from aperture.errors import ApertureError
from aperture.input import integer, text


def acquisition(data, pixels, depth):
    height, width = pixels.shape
    return {'device': text(data.get('device'), '设备'),
            'exposure': integer(data.get('exposure'), '曝光微秒', 1, 10_000_000),
            'width': width, 'height': height, 'depth': depth}


def require_match(first, second):
    if first != second:
        raise ApertureError('acquisition-mismatch', '设备、曝光、位深和全幅尺寸必须一致。', 422)
