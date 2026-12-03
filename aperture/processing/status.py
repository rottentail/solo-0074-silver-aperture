import numpy as np

VALID = 0
WEAK = 1
FLAT_LIMIT = 2
SCAN_LIMIT = 3
BELOW_DARK = 4
CLIPPED = 5
NAMES = ('有效', '跨度不足', '空窗饱和', '扫描饱和', '低于遮光', '输出截顶')
COLORS = np.array([(0, 0, 0), (231, 153, 53), (245, 108, 147), (165, 124, 249),
                   (51, 185, 209), (248, 95, 66)], dtype=np.uint8)


def tally(codes):
    return np.bincount(codes.ravel(), minlength=len(NAMES)).tolist()
