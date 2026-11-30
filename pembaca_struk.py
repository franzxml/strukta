"""Pembaca transkripsi struk dalam format SROIE."""

from pathlib import Path


def _bilangan_bulat(teks: str) -> bool:
    angka = teks.strip()
    if angka.startswith(("+", "-")):
        angka = angka[1:]
    return angka.isascii() and angka.isdecimal()


def baca_teks_box(lokasi: str | Path) -> str:
    """Ambil teks setelah delapan koordinat di setiap baris berkas SROIE.

    Pertahankan urutan baris, pemisah baris, dan koma yang menjadi bagian
    dari transkripsi. Laporkan lokasi baris jika format koordinat tidak valid.
    """
    lokasi = Path(lokasi)
    teks = []

    with lokasi.open(encoding="utf-8-sig", newline="") as berkas:
        for nomor_baris, baris in enumerate(berkas, start=1):
            if not baris.strip():
                teks.append(baris)
                continue

            kolom = baris.split(",", maxsplit=8)
            if len(kolom) != 9 or not all(
                _bilangan_bulat(koordinat)
                for koordinat in kolom[:8]
            ):
                raise ValueError(
                    f"{lokasi}:{nomor_baris}: baris harus berisi delapan "
                    "koordinat bilangan bulat diikuti teks"
                )

            teks.append(kolom[8])

    return "".join(teks)
