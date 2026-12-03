from aperture.calibration import profiles, reference
from aperture.capture import demo, frames
from aperture.packets import packet, verify
from aperture.presentation import result_view
from aperture.processing import runs
from aperture.web.requests import binary


def catalog(store):
    return {kind + 's': store.list(kind) for kind in ('frame', 'profile', 'result')}


POST = {
    '/api/aperture/frames': lambda store, data: frames.ingest(store, data, binary(data)),
    '/api/aperture/assess': reference.assess,
    '/api/aperture/profiles': profiles.publish,
    '/api/aperture/retire': lambda store, data: profiles.retire(store, data.get('profile')),
    '/api/aperture/correct': runs.execute,
    '/api/aperture/view': result_view.view,
    '/api/aperture/line': result_view.line,
    '/api/aperture/compare': result_view.compare,
    '/api/aperture/export': packet.export,
    '/api/aperture/verify': lambda store, data: verify.verify(binary(data)),
    '/api/aperture/demo': lambda store, data: demo.populate(store),
}
