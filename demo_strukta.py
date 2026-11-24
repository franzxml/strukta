"""Jalankan antarmuka demo Strukta pada komputer lokal."""

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ekstraksi_struk import ekstrak_struk


_FOLDER_ANTARMUKA = Path(__file__).resolve().parent / "antarmuka"
_HALAMAN = {
    "/": ("index.html", "text/html"),
    "/strukta.css": ("strukta.css", "text/css"),
    "/strukta.js": ("strukta.js", "text/javascript"),
}
_BATAS_TEKS = 12_000
_BATAS_MUATAN = 96 * 1024


class PelayanDemo(BaseHTTPRequestHandler):
    def _kirim(self, status: HTTPStatus, tipe: str, isi: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{tipe}; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.end_headers()
        self.wfile.write(isi)

    def _kirim_json(self, status: HTTPStatus, data: dict[str, str | None]) -> None:
        isi = json.dumps(data).encode("utf-8")
        self._kirim(status, "application/json", isi)

    def do_GET(self) -> None:
        halaman = _HALAMAN.get(self.path)
        if halaman is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        nama, tipe = halaman
        self._kirim(HTTPStatus.OK, tipe, (_FOLDER_ANTARMUKA / nama).read_bytes())

    def do_POST(self) -> None:
        if self.path != "/api/ekstrak":
            self._kirim_json(HTTPStatus.NOT_FOUND, {"pesan": "Alamat tidak ditemukan."})
            return

        if self.headers.get_content_type() != "application/json":
            self._kirim_json(
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                {"pesan": "Format kiriman harus berupa JSON."},
            )
            return

        try:
            ukuran = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            ukuran = 0
        if ukuran <= 0:
            self._kirim_json(HTTPStatus.BAD_REQUEST, {"pesan": "Kiriman kosong."})
            return
        if ukuran > _BATAS_MUATAN:
            self._kirim_json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                {"pesan": "Teks terlalu panjang. Maksimal 12.000 karakter."},
            )
            return

        try:
            data = json.loads(self.rfile.read(ukuran))
        except (ValueError, RecursionError):
            self._kirim_json(
                HTTPStatus.BAD_REQUEST, {"pesan": "Kiriman tidak dapat dibaca."}
            )
            return

        teks = data.get("teks") if isinstance(data, dict) else None
        if not isinstance(teks, str) or not teks.strip():
            self._kirim_json(HTTPStatus.BAD_REQUEST, {"pesan": "Masukkan teks struk."})
            return
        if len(teks) > _BATAS_TEKS:
            self._kirim_json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                {"pesan": "Teks terlalu panjang. Maksimal 12.000 karakter."},
            )
            return

        self._kirim_json(HTTPStatus.OK, ekstrak_struk(teks))


def main() -> None:
    parser = argparse.ArgumentParser(description="Buka demo Strukta di browser.")
    parser.add_argument(
        "--port", type=int, default=8000, help="Nomor port lokal (bawaan 8000)."
    )
    args = parser.parse_args()

    with ThreadingHTTPServer(("127.0.0.1", args.port), PelayanDemo) as server:
        print(f"Buka http://127.0.0.1:{server.server_port} di browser.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
