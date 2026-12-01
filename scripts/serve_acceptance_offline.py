"""Serve test data without a model key; guard this process's Python sockets."""
import argparse
import os
from pathlib import Path
import socket
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--frontend', type=Path, default=ROOT / 'frontend')
    parser.add_argument('--port', type=int, default=8121)
    args = parser.parse_args()
    directory = args.data_dir.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    os.environ.update(APPLYGUARD_LOCAL_DIR=str(directory),
                      APPLYGUARD_EVIDENCE_DIR=str(directory / 'evidence'),
                      APPLYGUARD_SETTINGS_PATH=str(directory / '.env'),
                      APPLYGUARD_AI_API_KEY=' ', APPLYGUARD_AI_BASE_URL='https://example.invalid/v1',
                      APPLYGUARD_PII_NER_MODE='off', APPLYGUARD_OCR_BACKEND='rapidocr')

    original_connect = socket.socket.connect
    def local_connect(sock, address):
        if not isinstance(address, tuple) or address[0] not in {'127.0.0.1', '::1', 'localhost'}:
            raise OSError('Acceptance server forbids external connections')
        return original_connect(sock, address)
    socket.socket.connect = local_connect
    socket.socket.connect_ex = lambda sock, address: (local_connect(sock, address) or 0)
    from backend import app
    os.environ['APPLYGUARD_AI_API_KEY'] = ''
    app.FRONTEND_DIR = args.frontend.resolve()
    server = app.create_server(port=args.port)
    print(f'OFFLINE_ACCEPTANCE http://127.0.0.1:{args.port}', flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
