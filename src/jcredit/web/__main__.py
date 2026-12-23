"""Open the Japanese pre-check page: python -m jcredit.web [--register register.csv]

The server listens on this computer only and keeps workbooks in memory.
"""

import argparse
import io
import json
import webbrowser
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from zipfile import BadZipFile

from jcredit.precheck import precheck
from jcredit.workbook import load

LIMIT = 60 * 1024 * 1024
HEADERS = {"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
           "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                                      "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, register=None, **kwargs):
        self.register = register
        super().__init__(*args, **kwargs)

    def log_message(self, *args):
        pass  # file names and requests stay out of the terminal

    def reply(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        for name, value in {"Content-Type": kind, "Content-Length": str(len(body)), **HEADERS}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, data: dict) -> None:
        self.reply(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def local(self) -> bool:
        """Refuse other host names, so a website cannot reach this server through DNS."""
        port = self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if not self.local():
            self.send_json(403, {"error": "forbidden"})
        elif self.path == "/":
            self.reply(200, files(__package__).joinpath("index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/status":
            self.send_json(200, {"register": self.register is not None})
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        # Other sites cannot send this header without permission the server never gives.
        if not self.local() or self.path != "/check" or self.headers.get("X-JCredit") != "1":
            self.close_connection = True
            return self.send_json(403, {"error": "forbidden"})
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or not 0 < int(size) <= LIMIT:
            self.close_connection = True
            return self.send_json(413, {"error": "ファイルが空か、大きすぎます（上限60MB）。"})
        try:
            book = load(io.BytesIO(self.rfile.read(int(size))))
            if not book.plots:
                return self.send_json(422, {"error": "情報記入シートに林分が記入されていません。"})
            self.send_json(200, {"plots": len(book.plots), "findings": precheck(book, self.register)})
        except (ValueError, KeyError, IndexError, StopIteration, BadZipFile, OSError):
            self.send_json(422, {"error": "FO-001の登録申請書類一式（Excel）として読み取れませんでした。"
                                          "ファイルの種類と、シートの構成を変えていないかを確認してください。"})


def main() -> None:
    parser = argparse.ArgumentParser(prog="jcredit.web", description=__doc__.splitlines()[0])
    parser.add_argument("--register", type=Path, help="Tottori forest register CSV")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    register = None
    if args.register:
        from jcredit.register import load_register
        register = load_register(args.register)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, register=register))
    address = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"{address} を開いてください。終了するには Ctrl+C を押します。", flush=True)
    if not args.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
