from aperture.errors import ApertureError


def text(value, name, maximum=80):
    if isinstance(value, str):
        value = value.strip()
        if 0 < len(value) <= maximum and value.isprintable():
            return value
    raise ApertureError('invalid-field', f'{name}需要可显示的文本（1–{maximum} 字符）。')


def integer(value, name, minimum, maximum):
    if type(value) is int and minimum <= value <= maximum:
        return value
    raise ApertureError('invalid-field', f'{name}需要 {minimum}–{maximum} 之间的整数。')
