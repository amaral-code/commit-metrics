"""Serve site/ em http://localhost:8000 com CORS liberado, para testar o Commitfolio apontando
para o JSON local antes de publicar (o GitHub Pages também responde com CORS aberto)."""

import functools
import http.server

from cm.config import RAIZ


class ComCors(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main(porta: int = 8000) -> None:
    pasta = RAIZ / "site"
    handler = functools.partial(ComCors, directory=str(pasta))
    print(f"servindo {pasta} em http://localhost:{porta}/commitfolio.json")
    http.server.ThreadingHTTPServer(("127.0.0.1", porta), handler).serve_forever()


if __name__ == "__main__":
    main()
