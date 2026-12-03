"""Observe production HTTP workflows with temporary data and known pixels."""
import argparse
import base64
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import zipfile

import numpy as np
from PIL import Image


class Desk:
    def __init__(self, root):
        self.server = subprocess.Popen([sys.executable, '-m', 'aperture', '--port', '0',
                                        '--data', str(root / 'desk.sqlite3')],
                                       stdout=subprocess.PIPE, text=True)
        self.url = self.server.stdout.readline().strip()
        if not self.url:
            raise RuntimeError('校正台未能启动。')

    def close(self):
        self.server.terminate()
        self.server.wait(timeout=5)
        self.server.stdout.close()

    def call(self, name, data=None, error=None):
        request = Request(self.url + '/api/aperture/' + name,
                          data=json.dumps(data).encode() if data is not None else None,
                          headers={'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=15) as response:
                payload = response.read()
                if error:
                    raise AssertionError(f'预期拒绝 {error}，但请求成功')
                return payload if response.headers.get_content_type() == 'application/zip' else json.loads(payload)
        except HTTPError as exc:
            detail = json.loads(exc.read())
            if detail['error'] != error:
                raise AssertionError(detail) from exc
            return detail


def encoded(data):
    return base64.b64encode(data).decode()


def png(values, mode='L'):
    if mode == 'I;16':
        image = Image.fromarray(np.array(values, dtype=np.uint16).reshape(2, 4))
    else:
        image = Image.new(mode, (4, 2))
        image.putdata(values)
    buf = BytesIO()
    image.save(buf, format='PNG')
    return buf.getvalue()


def ingest(desk, role, values, name=None, exposure=100, mode='L'):
    return desk.call('frames', {'role': role, 'name': name or role, 'device': '微型传感器',
                                'exposure': exposure, 'content': encoded(png(values, mode))})


def captures(desk):
    dark = ingest(desk, 'dark', [10] * 8)
    flat = ingest(desk, 'flat', [110, 10, 255, 110, 110, 110, 110, 110])
    scan = ingest(desk, 'scan', [70, 200, 50, 255, 8, 10, 11, 45])
    refs = {'dark': dark['id'], 'flat': flat['id'], 'floor': 5, 'name': '微型标定'}
    return refs, scan


def run(desk, refs, scan):
    profile = desk.call('profiles', refs)
    result = desk.call('correct', {'profile': profile['id'], 'scan': scan['id']})
    return profile, result


def capture_check(desk, refs, scan):
    duplicate = ingest(desk, 'scan', [70, 200, 50, 255, 8, 10, 11, 45], '别名')
    assert duplicate == scan and len(desk.call('catalog')['frames']) == 3
    assert scan['key'] == {'device': '微型传感器', 'depth': 8, 'exposure': 100, 'width': 4, 'height': 2}
    desk.call('frames', {'role': 'scan', 'name': '彩色输入', 'device': '微型传感器', 'exposure': 100,
                         'content': encoded(png([(1, 2, 3)] * 8, 'RGB'))}, 'png-mode')
    return scan['id']


def assess_check(desk, refs):
    reading = desk.call('assess', refs)['response']
    assert reading == {'pixels': 8, 'valid': 6, 'weak': 1, 'saturated': 1, 'sum': 600,
                       'mean': 100.0, 'minimum': 100, 'maximum': 100}
    desk.call('assess', dict(refs, dark=refs['flat']), 'frame-role')
    wrong = ingest(desk, 'flat', [150] * 8, exposure=101)
    desk.call('assess', dict(refs, flat=wrong['id']), 'acquisition-mismatch')
    return reading


def publish_check(desk, refs, profile):
    assert desk.call('profiles', refs) == profile and len(desk.call('catalog')['profiles']) == 1
    desk.call('profiles', dict(refs, floor=200), 'empty-reference')
    assert len(desk.call('catalog')['profiles']) == 1
    return profile['status']


def correct_check(desk, refs, scan, profile, result):
    assert result['status_counts'] == [4, 1, 1, 1, 1, 0]
    assert result['calibration'] == profile and result['scan'] == scan['id']
    dent = ingest(desk, 'flat', [6, 7, 7, 7, 7, 7, 7, 7])
    dark = ingest(desk, 'dark', [0] * 8)
    second = desk.call('profiles', dict(refs, dark=dark['id'], flat=dent['id'], floor=1))
    second_scan = ingest(desk, 'scan', [4] * 8)
    second_result = desk.call('correct', {'profile': second['id'], 'scan': second_scan['id']})
    # Mean reference is 55/8. Pixel zero has 55*4/(8*6) = 4.58..., others round to four.
    out = desk.call('line', {'result': second_result['id'], 'axis': 'row', 'coordinate': 0})
    assert out['corrected'] == [5, 4, 4, 4]
    dark16 = ingest(desk, 'dark', [1000] * 8, mode='I;16')
    flat16 = ingest(desk, 'flat', [1010] + [51000] * 7, mode='I;16')
    scan16 = ingest(desk, 'scan', [40000, 65535, 1000, 999, 50000, 50000, 50000, 50000], mode='I;16')
    _, result16 = run(desk, dict(refs, dark=dark16['id'], flat=flat16['id']), scan16)
    line16 = desk.call('line', {'result': result16['id'], 'axis': 'row', 'coordinate': 0})
    assert line16['corrected'] == [65535, 0, 0, 0] and line16['status'] == [5, 3, 0, 4]
    wrong = ingest(desk, 'scan', [50] * 8, exposure=101)
    desk.call('correct', {'profile': profile['id'], 'scan': wrong['id']}, 'acquisition-mismatch')
    return result['status_counts']


def preview_check(desk, result):
    opts = {'result': result['id'], 'window': [0, 0, 2, 1], 'black': 0, 'white': 100}
    colored = desk.call('view', opts)
    plain = desk.call('view', dict(opts, overlay=False))
    with Image.open(BytesIO(base64.b64decode(colored['corrected'].split(',')[1]))) as image:
        assert image.getpixel((0, 0)) == (153, 153, 153) and image.getpixel((1, 0)) == (231, 153, 53)
    assert colored['original'] == plain['original'] and colored['corrected'] != plain['corrected']
    desk.call('view', dict(opts, black=100), 'display-range')
    return colored['window']


def measure_check(desk, result):
    opts = {'result': result['id'], 'window': [0, 0, 4, 2], 'black': 1, 'white': 40}
    measured = desk.call('view', opts)['metrics']
    assert measured['mean'] == 24.0 and measured['sum'] == 96 and measured['valid'] == 4
    histogram = measured['histogram']
    assert sum(histogram['bins']) == 2 and histogram['below'] == histogram['above'] == 1
    empty = desk.call('view', dict(opts, window=[1, 0, 2, 1]))['metrics']
    assert empty['valid'] == 0 and empty['mean'] is None
    desk.call('view', dict(opts, window=[2, 1, 3, 1]), 'invalid-field')
    return measured['valid']


def line_check(desk, result):
    opts = {'result': result['id'], 'window': [1, 0, 3, 2], 'axis': 'column', 'coordinate': 1}
    line = desk.call('line', opts)
    assert line['original'] == [200, 10] and line['corrected'] == [0, 0] and line['status'] == [1, 0]
    row = desk.call('line', dict(opts, axis='row', coordinate=1))
    assert row['start'] == 1 and row['corrected'] == [0, 1, 35]
    desk.call('line', dict(opts, coordinate=0), 'invalid-field')
    return line['status']


def compare_check(desk, refs, scan, result):
    alternate = ingest(desk, 'flat', [210, 110, 210, 210, 110, 70, 110, 110], '另一空窗')
    _, second = run(desk, dict(refs, flat=alternate['id']), scan)
    data = {'left': result['id'], 'right': second['id'], 'window': [0, 0, 3, 2]}
    m = desk.call('compare', data)['metrics']
    assert m['joint'] == 3 and m['right_only'] == 2 and m['neither'] == 1
    assert m['min_delta'] < 0 and m['max_delta'] == 0
    new_scan = ingest(desk, 'scan', [100] * 8)
    _, new_result = run(desk, refs, new_scan)
    desk.call('compare', dict(data, right=new_result['id']), 'scan-mismatch')
    return m


def export_check(desk, result):
    data = {'result': result['id'], 'window': [1, 1, 3, 1]}
    payload = desk.call('export', data)
    assert desk.call('export', data) == payload
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        metadata = json.loads(archive.read('aperture.json'))
        assert metadata['window'] == data['window'] and metadata['metrics']['sum'] == 36
        with Image.open(BytesIO(archive.read('corrected.png'))) as image:
            assert list(image.get_flattened_data()) == [0, 1, 35] and image.size == (3, 1)
    desk.call('export', dict(data, window=[1, 1, 4, 1]), 'invalid-field')
    return payload


def verify_check(desk, result):
    payload = export_check(desk, result)
    check = desk.call('verify', {'content': encoded(payload)})
    assert check['verified'] and check['window'] == [1, 1, 3, 1]
    with zipfile.ZipFile(BytesIO(payload)) as original:
        data = {name: original.read(name) for name in original.namelist()}
    data['status.png'] += b'changed'
    buf = BytesIO()
    with zipfile.ZipFile(buf, 'w') as altered:
        for name, blob in data.items():
            altered.writestr(name, blob)
    desk.call('verify', {'content': encoded(buf.getvalue())}, 'packet-digest')
    return check['metrics']['valid']


def retire_check(desk, profile, scan, result):
    assert desk.call('retire', {'profile': profile['id']})['status'] == 'retired'
    desk.call('correct', {'profile': profile['id'], 'scan': scan['id']}, 'retired-profile')
    assert desk.call('view', {'result': result['id']})['metrics']['valid'] == 4
    return '旧结果仍可读取'


def demo_check(desk):
    demo = desk.call('demo', {})
    assert desk.call('demo', {}) == demo
    result = desk.call('view', {'result': demo['result']})
    assert result['window'] == [0, 0, 768, 480] and result['metrics']['pixels'] == 368640
    return result['metrics']['status_counts']


WORKFLOWS = ('capture', 'assess', 'publish', 'correct', 'preview', 'measure', 'line', 'compare', 'export', 'verify', 'demo', 'retire')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workflow', choices=('all', *WORKFLOWS), default='all', nargs='?')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='silver-aperture-') as tmp:
        root = Path(tmp)
        desk = Desk(root)
        try:
            refs, scan = captures(desk)
            profile, result = run(desk, refs, scan)
            checks = {'capture': lambda: capture_check(desk, refs, scan), 'assess': lambda: assess_check(desk, refs),
                      'publish': lambda: publish_check(desk, refs, profile),
                      'correct': lambda: correct_check(desk, refs, scan, profile, result),
                      'preview': lambda: preview_check(desk, result), 'measure': lambda: measure_check(desk, result),
                      'line': lambda: line_check(desk, result), 'compare': lambda: compare_check(desk, refs, scan, result),
                      'export': lambda: len(export_check(desk, result)), 'verify': lambda: verify_check(desk, result),
                      'demo': lambda: demo_check(desk), 'retire': lambda: retire_check(desk, profile, scan, result)}
            for action in WORKFLOWS if args.workflow == 'all' else (args.workflow,):
                print(f'{action}: {checks[action]()}')
        finally:
            desk.close()
        if args.workflow in ('all', 'retire'):
            restarted = Desk(root)
            try:
                assert restarted.call('view', {'result': result['id']})['metrics']['valid'] == 4
                restarted.call('correct', {'profile': profile['id'], 'scan': scan['id']}, 'retired-profile')
                print('restart: 校正图、状态图和标定状态保存成功')
            finally:
                restarted.close()


if __name__ == '__main__':
    main()
