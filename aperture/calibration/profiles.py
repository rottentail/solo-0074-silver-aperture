from aperture.calibration.reference import assess
from aperture.digest import identity
from aperture.errors import ApertureError
from aperture.input import text


def publish(store, data):
    name = text(data.get('name'), '标定名称')
    facts = dict(assess(store, data), name=name)
    if not facts['response']['valid']:
        raise ApertureError('empty-reference', '整张参考图没有有效跨度，不能发布标定。', 422)
    return store.add('profile', dict(facts, id=identity('cal', facts), status='active'))


def retire(store, profile_id):
    profile = store.get('profile', text(profile_id, '标定编号'))
    return store.replace(dict(profile, status='retired'))


def for_new_scan(store, profile_id):
    profile = store.get('profile', text(profile_id, '标定编号'))
    if profile['status'] != 'active':
        raise ApertureError('retired-profile', '此标定已经停用。', 409)
    return profile
