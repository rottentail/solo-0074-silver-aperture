import argparse
from pathlib import Path

from aperture.repository import Store
from aperture.web.server import Server


def main():
    cli = argparse.ArgumentParser(description='启动银窗胶片扫描校正台')
    cli.add_argument('--port', type=int, default=8036, help='HTTP 端口，0 使用空闲端口')
    cli.add_argument('--data', type=Path, default=Path('.silver-aperture/aperture.sqlite3'), help='SQLite 文件路径')
    args = cli.parse_args()
    store = Store(args.data)
    try:
        with Server(('127.0.0.1', args.port), store) as server:
            print(f'http://127.0.0.1:{server.server_port}', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    finally:
        store.db.close()


if __name__ == '__main__':
    main()
