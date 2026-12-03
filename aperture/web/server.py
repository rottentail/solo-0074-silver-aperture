from http.server import BaseHTTPRequestHandler, HTTPServer
import logging
import mimetypes
from pathlib import Path
from urllib.parse import urlsplit

from aperture.digest import json_bytes
from aperture.errors import ApertureError
from aperture.web import requests, routes

WEB = Path(__file__).resolve().parents[2] / 'web'
STATIC = {'/' + item.name: item for item in WEB.iterdir() if item.suffix in {'.css', '.js', '.html', '.ico'}}
STATIC['/'] = WEB / 'index.html'


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(12)
        super().setup()

    def respond(self, status, content, mime, **headers):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(content)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        for name, value in headers.items():
            self.send_header(name.replace('_', '-'), value)
        self.end_headers()
        self.wfile.write(content)

    def json(self, status, data):
        self.respond(status, json_bytes(data), 'application/json; charset=utf-8')

    def do_GET(self):
        self.handle_request(self.get)

    def do_POST(self):
        self.handle_request(self.post)

    def handle_request(self, action):
        try:
            action(urlsplit(self.path).path)
        except ApertureError as exc:
            self.json(exc.status, {'error': exc.code, 'message': str(exc)})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return
        except Exception:
            logging.exception('Aperture request failed')
            self.json(500, {'error': 'internal', 'message': '处理请求时出现内部错误。'})

    def get(self, path):
        if path == '/api/aperture/catalog':
            self.json(200, routes.catalog(self.server.store))
        elif path in STATIC:
            file = STATIC[path]
            mime = mimetypes.guess_type(str(file))[0] or 'application/octet-stream'
            self.respond(200, file.read_bytes(), mime + '; charset=utf-8')
        else:
            raise ApertureError('route-missing', '找不到此页面。', 404)

    def post(self, path):
        handler = routes.POST.get(path)
        if handler is None:
            raise ApertureError('route-missing', '找不到此操作。', 404)
        origin = self.headers.get('Origin')
        if origin is not None and origin != f'http://{self.headers.get("Host")}':
            raise ApertureError('origin', '只接受当前工作台发起的操作。', 403)
        result = handler(self.server.store, requests.read(self))
        if isinstance(result, bytes):
            self.respond(200, result, 'application/zip', Content_Disposition='attachment; filename="aperture-crop.zip"')
        else:
            self.json(200, result)

    def log_message(self, *_):
        pass


class Server(HTTPServer):
    def __init__(self, address, store):
        self.store = store
        super().__init__(address, Handler)
