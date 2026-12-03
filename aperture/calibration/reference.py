import numpy as np

from aperture.capture import frames
from aperture.capture.key import require_match
from aperture.input import integer


def field(dark, flat, limit, floor):
    span = flat.astype(np.int64) - dark.astype(np.int64)
    saturated = flat == limit
    return span, saturated, (span >= floor) & ~saturated


def response_stats(span, saturated, valid):
    samples = span[valid]
    count = int(samples.size)
    total = int(samples.sum())
    return {'pixels': span.size, 'valid': count, 'saturated': int(np.count_nonzero(saturated)),
            'weak': int(np.count_nonzero(~saturated & ~valid)), 'sum': total,
            'mean': total / count if count else None, 'minimum': int(samples.min()) if count else None,
            'maximum': int(samples.max()) if count else None}


def assess(store, data):
    dark = frames.get(store, data.get('dark'), 'dark')
    flat = frames.get(store, data.get('flat'), 'flat')
    require_match(dark['key'], flat['key'])
    limit = (1 << dark['key']['depth']) - 1
    floor = integer(data.get('floor'), '最小有效跨度', 1, limit)
    response = field(frames.pixels(store, dark), frames.pixels(store, flat), limit, floor)
    return {'dark': dark['id'], 'flat': flat['id'], 'key': dark['key'], 'floor': floor,
            'dark_sha256': dark['sha256'], 'flat_sha256': flat['sha256'],
            'response': response_stats(*response)}
