from aperture.calibration import profiles
from aperture.capture import frames
from aperture.capture.encode import png_bytes
from aperture.capture.synthetic import acquisition_planes
from aperture.errors import ApertureError
from aperture.processing import runs


def populate(store):
    kit = [('scan', '山脊与水线 · 07'), ('dark', '遮光参考 · 07'),
           ('flat', '空窗参考 · 07A'), ('flat', '空窗参考 · 07B')]
    scan, dark, first, second = [frames.ingest(store,
        {'name': name, 'role': role, 'device': '透射台 A', 'exposure': 12000}, png_bytes(values))
        for (role, name), values in zip(kit, acquisition_planes(), strict=True)]
    results = []
    for name, flat in [('标定 A · 均匀空窗', first), ('标定 B · 灯场漂移', second)]:
        profile = profiles.publish(store, {'name': name, 'dark': dark['id'], 'flat': flat['id'], 'floor': 512})
        data = {'scan': scan['id'], 'profile': profile['id']}
        try:
            result = store.get('result', runs.result_id(data))
        except ApertureError as exc:
            if exc.code != 'not-found':
                raise
            result = runs.execute(store, data)
        results.append(result['id'])
    return {'result': results[0], 'alternate': results[1]}
