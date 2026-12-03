import numpy as np

from aperture.calibration.reference import field
from aperture.processing import status


MAX_RESULT = 65535


def correct(scan, dark, flat, limit, floor, total, count):
    span, flat_limit, reference_good = field(dark, flat, limit, floor)
    status_plane = np.full(scan.shape, status.WEAK, dtype=np.uint8)
    status_plane[flat_limit] = status.FLAT_LIMIT
    scan_limit = scan == limit
    status_plane[reference_good & scan_limit] = status.SCAN_LIMIT
    signal = scan.astype(np.int64) - dark
    signal_good = reference_good & ~scan_limit
    status_plane[signal_good & (signal < 0)] = status.BELOW_DARK
    candidates = signal_good & (signal >= 0)

    # Bounds of the input plane keep twice the largest numerator below 2**63.
    divisor = count * span[candidates]
    rounded = (2 * total * signal[candidates] + divisor) // (2 * divisor)
    output = np.zeros(scan.shape, dtype=np.uint16)
    status_plane[candidates] = np.where(rounded > MAX_RESULT, status.CLIPPED, status.VALID)
    output[candidates] = np.minimum(rounded, MAX_RESULT).astype(np.uint16)
    return output, status_plane
