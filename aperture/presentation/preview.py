import numpy as np

from aperture.errors import ApertureError
from aperture.input import integer
from aperture.presentation.stats import histogram, summarize
from aperture.processing.status import COLORS


def levels(data, depth):
    black = integer(data.get('black', 0), '显示黑位', 0, 65534)
    white = integer(data.get('white', (1 << depth) - 1), '显示白位', 1, 65535)
    if black >= white:
        raise ApertureError('display-range', '显示白位必须高于黑位。')
    return black, white


def display(values, black, white, codes=None):
    scaled = np.clip((values.astype(np.int32) - black) * 255 // (white - black), 0, 255)
    result = scaled.astype(np.uint8)
    if codes is None:
        return result
    rgb = np.repeat(result[:, :, None], 3, axis=2)
    invalid = codes != 0
    rgb[invalid] = COLORS[codes[invalid]]
    return rgb


def measure(values, codes, black, white):
    return dict(summarize(values, codes), histogram=histogram(values, codes, black, white))
