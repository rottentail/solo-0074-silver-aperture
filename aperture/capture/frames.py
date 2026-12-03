from aperture.capture.key import acquisition
from aperture.capture.png import load_gray
from aperture.digest import identity, sha256
from aperture.errors import ApertureError
from aperture.input import text

ROLES = ('scan', 'dark', 'flat')


def ingest(store, data, payload):
    role = data.get('role')
    if role not in ROLES:
        raise ApertureError('frame-role', '请选择扫描、遮光或空窗角色。')
    name = text(data.get('name'), '帧名称')
    pixels, depth = load_gray(payload)
    facts = {'key': acquisition(data, pixels, depth), 'sha256': sha256(payload), 'role': role}
    info = dict(facts, name=name, id=identity('frame', facts))
    return store.add('frame', info, {'original': payload})


def get(store, frame_id, role):
    info = store.get('frame', text(frame_id, '帧编号'))
    if info['role'] != role:
        raise ApertureError('frame-role', '所选帧的采集角色不匹配。', 422)
    return info


def pixels(store, info):
    return load_gray(store.plane(info['id'], 'original'))[0]
