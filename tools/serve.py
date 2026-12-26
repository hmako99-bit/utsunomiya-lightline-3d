"""手元確認用の簡易サーバー。使い方: python tools/serve.py [ポート]  → http://localhost:8123/"""
import functools, http.server, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.glb': 'model/gltf-binary', '.js': 'text/javascript'}

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128      # モデルとスクリプトの同時読み込みを取りこぼさない


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8123
print(f'http://localhost:{port}/  （終了は Ctrl+C）', flush=True)
Server(('127.0.0.1', port), functools.partial(Handler, directory=ROOT)).serve_forever()
