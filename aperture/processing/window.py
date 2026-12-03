from dataclasses import dataclass

from aperture.errors import ApertureError
from aperture.input import integer


@dataclass(frozen=True)
class Window:
    x: int
    y: int
    width: int
    height: int

    @classmethod
    def read(cls, value, key):
        width, height = key['width'], key['height']
        if value is None:
            return cls(0, 0, width, height)
        if not isinstance(value, list) or len(value) != 4:
            raise ApertureError('window-shape', '裁区需要四个整数坐标。')
        x = integer(value[0], '裁区 X', 0, width - 1)
        y = integer(value[1], '裁区 Y', 0, height - 1)
        w = integer(value[2], '裁区宽度', 1, width - x)
        h = integer(value[3], '裁区高度', 1, height - y)
        return cls(x, y, w, h)

    def crop(self, pixels):
        return pixels[self.y:self.y + self.height, self.x:self.x + self.width]

    def coordinates(self):
        return [self.x, self.y, self.width, self.height]
