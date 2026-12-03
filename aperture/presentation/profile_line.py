from aperture.errors import ApertureError
from aperture.input import integer


def samples(raw, values, codes, window, data):
    axis = data.get('axis')
    if axis == 'row':
        y = integer(data.get('coordinate'), '扫描线 Y', window.y, window.y + window.height - 1)
        x = slice(window.x, window.x + window.width)
        index = (y, x)
        start = window.x
    elif axis == 'column':
        x = integer(data.get('coordinate'), '扫描线 X', window.x, window.x + window.width - 1)
        y = slice(window.y, window.y + window.height)
        index = (y, x)
        start = window.y
    else:
        raise ApertureError('line-axis', '扫描线方向须为行或列。')
    return {'axis': axis, 'coordinate': data['coordinate'], 'start': start,
            'original': raw[index].tolist(), 'corrected': values[index].tolist(),
            'status': codes[index].tolist()}
