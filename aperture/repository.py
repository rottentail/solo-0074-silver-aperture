import json
import sqlite3

from aperture.digest import json_bytes, sha256
from aperture.errors import ApertureError


class Store:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS records (
                seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, info BLOB NOT NULL
            );
            CREATE INDEX IF NOT EXISTS record_kind ON records(kind, seq);
            CREATE TABLE IF NOT EXISTS planes (
                owner TEXT REFERENCES records(id), channel TEXT, payload BLOB NOT NULL, digest TEXT NOT NULL,
                PRIMARY KEY(owner, channel)
            );
        ''')

    def add(self, kind, info, planes=None):
        with self.db:
            cursor = self.db.execute('INSERT OR IGNORE INTO records(id, kind, info) VALUES (?, ?, ?)',
                                     (info['id'], kind, json_bytes(info)))
            if cursor.rowcount:
                self.db.executemany('INSERT INTO planes VALUES (?, ?, ?, ?)',
                    [(info['id'], key, data, sha256(data)) for key, data in (planes or {}).items()])
        return self.get(kind, info['id'])

    def replace(self, info):
        with self.db:
            self.db.execute('UPDATE records SET info=? WHERE id=?', (json_bytes(info), info['id']))
        return info

    def get(self, kind, key):
        row = self.db.execute('SELECT info FROM records WHERE kind=? AND id=?', (kind, key)).fetchone()
        if row is None:
            raise ApertureError('not-found', '找不到请求的记录。', 404)
        return json.loads(row[0])

    def list(self, kind):
        return [json.loads(row[0]) for row in self.db.execute(
            'SELECT info FROM records WHERE kind=? ORDER BY seq DESC', (kind,))]

    def plane(self, owner, channel):
        row = self.db.execute('SELECT payload, digest FROM planes WHERE owner=? AND channel=?',
                              (owner, channel)).fetchone()
        if row is None or sha256(row[0]) != row[1]:
            raise ApertureError('storage-integrity', '保存的图像通道缺失或已损坏。', 500)
        return row[0]
