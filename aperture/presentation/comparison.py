import numpy as np

from aperture.errors import ApertureError


def require_same_scan(left, right):
    if left['scan'] != right['scan']:
        raise ApertureError('scan-mismatch', '只能对照同一张原始扫描的校正结果。', 422)


def difference(left, left_status, right, right_status):
    good_left, good_right = left_status == 0, right_status == 0
    joint = good_left & good_right
    left_only, right_only = good_left & ~good_right, good_right & ~good_left
    delta = right[joint].astype(np.int32) - left[joint].astype(np.int32)
    absolute = np.abs(delta)
    amount = int(delta.size)
    report = {'joint': amount, 'left_only': int(left_only.sum()), 'right_only': int(right_only.sum()),
              'neither': int((~good_left & ~good_right).sum()), 'changed': int(np.count_nonzero(delta)),
              'min_delta': int(delta.min()) if amount else None, 'max_delta': int(delta.max()) if amount else None,
              'mean_delta': float(delta.mean()) if amount else None,
              'mean_absolute': float(absolute.mean()) if amount else None}
    image = np.full((*left.shape, 3), 25, dtype=np.uint8)
    image[left_only] = (244, 172, 47)
    image[right_only] = (78, 209, 116)
    if amount:
        strength = absolute * 150 // max(1, int(absolute.max()))
        image[joint] = np.column_stack((85 + np.where(delta > 0, strength, 0),
                                        85 - strength // 4,
                                        85 + np.where(delta < 0, strength, 0)))
    return report, image
