import hashlib
import json


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def identity(namespace, value):
    return namespace + '-' + sha256(json_bytes(value))[:24]
