import numpy as np

from aperture.capture.png import load_gray
from aperture.errors import ApertureError
from aperture.input import text
from aperture.processing.status import NAMES


def validate_pair(corrected, status, shape):
    values, depth = load_gray(corrected)
    codes, code_depth = load_gray(status)
    if depth != 16 or code_depth != 8 or values.shape != shape or codes.shape != shape:
        raise ApertureError('plane-layout', '图像通道的尺寸或位深与记录不符。')
    if np.any(codes >= len(NAMES)):
        raise ApertureError('status-code', '状态图含未知状态码。')
    if np.any((codes != 0) & np.where(codes == 5, values != 65535, values != 0)):
        raise ApertureError('plane-consistency', '校正值和状态图的占位语义不一致。')
    return values, codes


def read(store, result_id):
    report = store.get('result', text(result_id, '校正编号'))
    key = report['key']
    try:
        values, codes = validate_pair(store.plane(result_id, 'corrected'), store.plane(result_id, 'status'),
                                      (key['height'], key['width']))
    except ApertureError as exc:
        raise ApertureError('storage-integrity', '已保存的校正图和状态图无法读取。', 500) from exc
    return report, values, codes
