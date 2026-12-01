"""Pembaca transkripsi struk dalam format SROIE."""

from io import StringIO
from pathlib import Path


# Berfungsi untuk memeriksa apakah satu koordinat berisi angka bulat.
# Koordinat boleh diawali tanda plus atau minus.
def _bilangan_bulat(teks: str) -> bool:
    angka = teks.strip()
    if angka.startswith(("+", "-")):
        angka = angka[1:]
    return angka.isascii() and angka.isdecimal()


# Berfungsi untuk mengambil tulisan struk dari satu baris box SROIE.
# Delapan angka pertama adalah koordinat. Fungsi mengembalikan teks setelahnya.
def _teks_baris_box(baris: str) -> str | None:
    if not baris.strip():
        return baris

    kolom = baris.split(",", maxsplit=8)
    if len(kolom) == 9 and all(_bilangan_bulat(nilai) for nilai in kolom[:8]):
        return kolom[8]
    return None


# Berfungsi untuk menyiapkan masukan yang ditempel di Streamlit.
# Masukan box dibersihkan dari koordinat. Masukan teks biasa diteruskan langsung.
def normalisasi_teks_struk(teks: str) -> str:
    """Buang koordinat jika seluruh masukan berbentuk transkripsi box SROIE."""
    hasil = []
    for baris in StringIO(teks.removeprefix("\ufeff"), newline=""):
        isi = _teks_baris_box(baris)
        if isi is None:
            return teks
        hasil.append(isi)
    return "".join(hasil)


# Berfungsi untuk membaca berkas box SROIE dan menggabungkan tulisan dari semua baris.
# Format koordinat yang keliru dilaporkan beserta nama berkas dan nomor barisnya.
def baca_teks_box(lokasi: str | Path) -> str:
    """Ambil teks setelah delapan koordinat di setiap baris berkas SROIE.

    Pertahankan urutan baris, pemisah baris, dan koma yang menjadi bagian
    dari transkripsi. Laporkan lokasi baris jika format koordinat tidak valid.
    """
    lokasi = Path(lokasi)
    teks = []

    with lokasi.open(encoding="utf-8-sig", newline="") as berkas:
        for nomor_baris, baris in enumerate(berkas, start=1):
            isi = _teks_baris_box(baris)
            if isi is None:
                raise ValueError(
                    f"{lokasi}:{nomor_baris}: baris harus berisi delapan "
                    "koordinat bilangan bulat diikuti teks"
                )
            teks.append(isi)

    return "".join(teks)
