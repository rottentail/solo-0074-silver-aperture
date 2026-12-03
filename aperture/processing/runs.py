from aperture.calibration import profiles
from aperture.capture import frames
from aperture.capture.encode import png_bytes
from aperture.capture.key import require_match
from aperture.digest import identity, sha256
from aperture.processing.flatfield import correct
from aperture.processing.status import tally

ALGORITHM = 'aperture-flat-v1'


def result_id(data):
    facts = {"scan": data["scan"], "profile": data["profile"], "algorithm": ALGORITHM}
    return identity("result", facts)


def execute(store, data):
    scan = frames.get(store, data.get('scan'), 'scan')
    profile = profiles.for_new_scan(store, data.get('profile'))
    require_match(scan['key'], profile['key'])
    dark = frames.get(store, profile['dark'], 'dark')
    flat = frames.get(store, profile['flat'], 'flat')
    image, status = correct(frames.pixels(store, scan), frames.pixels(store, dark), frames.pixels(store, flat),
                            (1 << scan['key']['depth']) - 1, profile['floor'],
                            profile['response']['sum'], profile['response']['valid'])
    planes = {'corrected': png_bytes(image), 'status': png_bytes(status)}
    facts = {'scan': scan['id'], 'profile': profile['id'], 'algorithm': ALGORITHM}
    record = dict(facts, id=result_id(facts), key=scan['key'], name=scan['name'],
                  source_sha256=scan['sha256'], calibration=profile,
                  status_counts=tally(status), digests={key: sha256(blob) for key, blob in planes.items()})
    return store.add('result', record, planes)
