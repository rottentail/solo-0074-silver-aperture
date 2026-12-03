import numpy as np

from aperture.processing.status import tally


def summarize(values, codes):
    valid = values[codes == 0]
    count = int(valid.size)
    total = int(valid.sum())
    return {'pixels': int(codes.size), 'valid': count, 'status_counts': tally(codes), 'sum': total,
            'mean': total / count if count else None, 'low': int(valid.min()) if count else None,
            'high': int(valid.max()) if count else None}


def histogram(values, codes, black, white):
    samples = values[codes == 0].astype(np.int32)
    inside = samples[(samples >= black) & (samples <= white)]
    bins = (inside - black) * 32 // (white - black + 1)
    return {'black': black, 'white': white, 'bins': np.bincount(bins, minlength=32).tolist(),
            'below': int((samples < black).sum()), 'above': int((samples > white).sum())}
