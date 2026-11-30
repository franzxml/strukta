"""Ekstraksi nama, tanggal, dan total dari transkripsi struk dengan spaCy."""

import argparse
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import lru_cache
import json

import spacy
from spacy.tokens import Span

from pembaca_struk import baca_teks_box


MODEL = "en_core_web_sm"
_BULAN = {
    variasi: nomor
    for nomor, nama in enumerate(
        "JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER".split(),
        start=1,
    )
    for variasi in (nama, nama[:3])
}
_TANGGAL_TRANSAKSI = (
    "TRANSACTION DATE", "INVOICE DATE", "RECEIPT DATE", "BILL DATE",
    "TANGGAL TRANSAKSI", "TARIKH TRANSAKSI",
)
_TANGGAL_UMUM = ("DATE / TIME", "DATE/TIME", "DATE & TIME", "DATE TIME", "DATE", "TANGGAL", "TARIKH")
_TANGGAL_LAIN = (
    "DUE DATE", "EXPIRY DATE", "EXPIRATION DATE", "PRINT DATE", "DATE OF BIRTH",
    "DATE OF EXPIRY", "DATE DUE", "DATE PRINTED", "VALID UNTIL", "BEST BEFORE",
    "TANGGAL JATUH TEMPO", "TANGGAL CETAK", "TARIKH LUPUT",
)
_NAMA_TOKO = ("MERCHANT NAME", "STORE NAME", "SHOP NAME", "COMPANY NAME", "NAMA TOKO", "NAMA KEDAI", "SOLD BY")
_JUDUL = {
    "RECEIPT", "SALES RECEIPT", "OFFICIAL RECEIPT", "DUPLICATED RECEIPT",
    "INVOICE", "TAX INVOICE", "SIMPLIFIED TAX INVOICE", "CASH BILL", "CASH", "GUEST CHECK",
    "THIS IS NOT A RECEIPT", "WELCOME", "THANK YOU", "PLEASE COME AGAIN",
}
_IDENTITAS = (
    "ADDRESS", "ALAMAT", "TEL", "TELEPHONE", "TELEFON", "PHONE", "FAX", "EMAIL",
    "CO. REG", "CO.REG", "COMPANY REG", "GST ID", "GST NO", "SST ID", "SST NO",
    "ROC NO", "REG NO", "SSM NO", "STORE NO", "OUTLET NO", "BRANCH NO",
)
_BADAN_USAHA = ("SDN BHD", "SENDIRIAN BERHAD", "BERHAD", "ENTERPRISE", "TRADING", "PLT")
_AWAL_TRANSAKSI = (
    "DOCUMENT NO", "DOC NO", "INVOICE NO", "BILL NO", "RECEIPT NO", "TRANSACTION NO",
    "BILL TO", "CASHIER", "KASIR", "CUSTOMER", "PELANGGAN", "MEMBER", "QTY", "ITEM", "DESCRIPTION",
    "TOTAL", "SUBTOTAL", "GRAND TOTAL",
)
_JALAN = {"JALAN", "JLN", "LORONG", "PERSIARAN", "LEBUH"}
_LANJUTAN_ALAMAT = {"TAMAN", "KAWASAN", "BANDAR", "KAMPUNG", "SEKSYEN", "TINGKAT"}
_TOTAL_BULAT = ("TOTAL ROUNDED", "ROUNDED TOTAL", "ROUND D TOTAL", "ROUND'D TOTAL")
_TOTAL_AKHIR = (
    "TOTAL AMOUNT PAYABLE", "TOTAL AMT PAYABLE", "TOTAL PAYABLE", "AMOUNT PAYABLE",
    "AMOUNT DUE", "GRAND TOTAL", "TOTAL DUE", "TOTAL TO PAY", "TOTAL BAYAR", "JUMLAH BAYAR",
    "TOTAL SALES (INCLUSIVE OF GST)", "NET AMOUNT", "NET AMT",
)
_TOTAL_BIASA = ("TOTAL AMOUNT", "TOTAL AMT", "TOTAL")
_PENYESUAIAN = ("ROUNDING ADJUSTMENT", "ROUNDING ADJ", "ROUNDING", "ROUND ADJ")
_BARIS_FINANSIAL = (
    *_TOTAL_BULAT, *_TOTAL_AKHIR, *_TOTAL_BIASA, *_PENYESUAIAN,
    "SUBTOTAL", "PAID AMOUNT", "CASH PAID", "CARD PAID", "CASH", "CHANGE",
)
_MATA_UANG = ("(MYR)", "(RM)", "MYR", "RM")


@dataclass
class _Struk:
    baris: list[str]
    entitas: dict[int, list[Span]]


@lru_cache(maxsize=1)
def _nlp():
    return spacy.load(MODEL, exclude=["tagger", "parser", "attribute_ruler", "lemmatizer"])


def _analisis(teks: str) -> _Struk:
    baris = [" ".join(isi.split()) for isi in teks.splitlines() if isi.strip()]
    if not baris:
        return _Struk([], {})
    dokumen = _nlp()("\n".join(baris))
    awal_baris = [0]
    for isi in baris[:-1]:
        awal_baris.append(awal_baris[-1] + len(isi) + 1)
    entitas = defaultdict(list)
    for entitas_model in dokumen.ents:
        if "\n" not in entitas_model.text:
            indeks = bisect_right(awal_baris, entitas_model.start_char) - 1
            entitas[indeks].append(entitas_model)
    return _Struk(baris, entitas)


def _sisa_label(teks: str, kumpulan: tuple[str, ...]) -> str | None:
    huruf_besar = teks.upper()
    for label in kumpulan:
        if huruf_besar.startswith(label):
            sisa = teks[len(label):]
            if not sisa or not (sisa[0].isalnum() or sisa[0] == "_"):
                return sisa.lstrip(" :=.")
    return None


def _angka(teks: str) -> bool:
    return teks.isascii() and teks.isdecimal()


def _pilih(kandidat):
    return next(iter(kandidat)) if len(kandidat) == 1 else None


def _baca_tanggal(teks: str) -> str | None:
    teks = teks.lstrip(" :=")
    for pemisah in ("/", "-", "."):
        teks = teks.replace(pemisah, f" {pemisah} ")
    token = teks.split()
    if len(token) >= 5 and token[1] in {"/", "-", "."} and token[1] == token[3]:
        hari, bulan, tahun = token[0], token[2], token[4].rstrip(",")
        if len(token) > 5 and token[5] in {"/", "-", "."} and len(token) > 6:
            if _angka(token[6]):
                return None
        if len(hari) == 4:
            hari, tahun = tahun, hari
    elif len(token) >= 3 and token[1].upper() in _BULAN:
        hari, bulan, tahun = token[0], token[1], token[2].rstrip(",")
    else:
        return None

    nomor_bulan = int(bulan) if _angka(bulan) and len(bulan) <= 2 else _BULAN.get(bulan.upper())
    if nomor_bulan is None or not _angka(hari) or len(hari) > 2:
        return None
    if not _angka(tahun) or len(tahun) not in {2, 4}:
        return None
    angka_tahun = int(tahun) + (2000 if len(tahun) == 2 else 0)
    try:
        return date(angka_tahun, nomor_bulan, int(hari)).isoformat()
    except ValueError:
        return None


def _tanggal_struk(struk: _Struk) -> str | None:
    transaksi, umum, awal, dari_model = set(), set(), set(), set()
    dilewati = -1
    for indeks, isi in enumerate(struk.baris):
        if indeks == dilewati:
            continue
        sisa_lain = _sisa_label(isi, _TANGGAL_LAIN)
        if sisa_lain is not None:
            if sisa_lain == "" and indeks + 1 < len(struk.baris):
                if _baca_tanggal(struk.baris[indeks + 1]):
                    dilewati = indeks + 1
            continue

        sisa = _sisa_label(isi, _TANGGAL_TRANSAKSI)
        tujuan = transaksi
        if sisa is None:
            sisa = _sisa_label(isi, _TANGGAL_UMUM)
            tujuan = umum
        if sisa is not None and (not sisa or sisa[0].isascii() and sisa[0].isdigit()):
            nilai = _baca_tanggal(sisa)
            if not sisa and indeks + 1 < len(struk.baris):
                nilai = _baca_tanggal(struk.baris[indeks + 1])
                if nilai:
                    dilewati = indeks + 1
            tujuan.add(nilai)
            continue

        if nilai := _baca_tanggal(isi):
            awal.add(nilai)
        for entitas in struk.entitas.get(indeks, ()):
            if entitas.label_ == "DATE" and (nilai := _baca_tanggal(entitas.text)):
                dari_model.add(nilai)

    for kandidat in (transaksi, umum, awal, dari_model):
        if kandidat:
            return _pilih(kandidat - {None})
    return None


def _baris_identitas(teks: str) -> bool:
    teks = teks.strip(" ()")
    if not teks:
        return False
    if _sisa_label(teks, _IDENTITAS) is not None:
        return True
    kata = teks.upper().replace(",", " ").replace(".", " ").split()
    if not kata:
        return False
    pertama = kata[0]
    if pertama in _JALAN:
        return True
    if pertama in {"NO", "LOT"} and len(kata) > 1 and kata[1][0].isdigit():
        return True
    if pertama.startswith("NO") and len(pertama) > 2 and pertama[2:].isdigit():
        return True
    if pertama[0].isdigit() and (set(kata[1:4]) & _JALAN or len(pertama) == 5 and _angka(pertama)):
        return True
    kode, _, akhiran = pertama.partition("-")
    digit = kode.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    return len(kata) == 1 and len(digit) >= 6 and _angka(digit) and (not akhiran or akhiran.isalnum())


def _calon_nama(teks: str) -> bool:
    bentuk = teks.upper().strip(" -=*!.").replace(".", "")
    if not any(c.isalpha() for c in teks) or bentuk in _JUDUL or bentuk in _BADAN_USAHA:
        return False
    if _baris_identitas(teks) or _sisa_label(teks, _AWAL_TRANSAKSI) is not None or _baca_tanggal(teks):
        return False
    akhir = teks.rsplit(maxsplit=1)[-1]
    return "." not in akhir or _nominal(akhir) is None


def _nama_struk(struk: _Struk) -> str | None:
    kepala = struk.baris[:16]
    eksplisit = set()
    calon = []
    for indeks, isi in enumerate(kepala):
        berikutnya = kepala[indeks + 1] if indeks + 1 < len(kepala) else ""
        label = _sisa_label(isi, _NAMA_TOKO)
        if label is not None:
            nama = label or berikutnya
            if _calon_nama(nama):
                eksplisit.add(nama)
            continue
        if (
            _sisa_label(isi, _AWAL_TRANSAKSI + _TANGGAL_TRANSAKSI + _TANGGAL_UMUM) is not None
            or _baca_tanggal(isi)
        ):
            break
        if isi.upper().strip(" -=*!.") in _JUDUL and (eksplisit or calon):
            break
        if not _calon_nama(isi):
            continue

        nama = isi
        akhiran = berikutnya.upper().replace(".", "")
        if akhiran in _BADAN_USAHA:
            nama = f"{isi} {berikutnya}"
            berikutnya = kepala[indeks + 2] if indeks + 2 < len(kepala) else ""
        entitas = struk.entitas.get(indeks, ())
        skor = 0
        if any(ent.label_ == "ORG" for ent in entitas):
            skor += 5
        if any(ent.label_ == "PERSON" and ent.text == isi for ent in entitas):
            skor -= 5
        if nama.upper().replace(".", "").endswith(_BADAN_USAHA):
            skor += 4
        if _baris_identitas(berikutnya):
            skor += 3
        if indeks > 0 and isi.split()[0].upper() in _LANJUTAN_ALAMAT:
            skor -= 6
        if indeks < 2:
            skor += 1
        calon.append((skor, nama))

    if eksplisit:
        return _pilih(eksplisit)
    if not calon:
        return None
    tertinggi = max(skor for skor, _ in calon)
    return _pilih({nama for skor, nama in calon if skor == tertinggi and skor >= 0})


def _nominal(teks: str) -> Decimal | None:
    teks = teks.strip(" :=")
    tanda = ""
    if teks.startswith(("-", "+")):
        tanda, teks = teks[0], teks[1:].lstrip()
    for mata_uang in _MATA_UANG:
        if teks.upper().startswith(mata_uang):
            teks = teks[len(mata_uang):].lstrip(" :")
            break
        if teks.upper().endswith(mata_uang):
            teks = teks[:-len(mata_uang)].rstrip()
            break
    if teks.startswith(("-", "+")):
        if tanda:
            return None
        tanda, teks = teks[0], teks[1:].lstrip()
    bulat, titik, desimal = teks.partition(".")
    kelompok = bulat.split(",")
    if not all(_angka(bagian) for bagian in kelompok):
        return None
    if len(kelompok) > 1 and not (len(kelompok[0]) <= 3 and all(len(bagian) == 3 for bagian in kelompok[1:])):
        return None
    if titik and (not _angka(desimal) or len(desimal) > 2):
        return None
    return Decimal(tanda + teks.replace(",", ""))


def _nominal_berikutnya(baris: list[str], indeks: int, sisa: str) -> tuple[Decimal, int] | None:
    if not sisa or sisa.upper().strip(" :") in _MATA_UANG:
        indeks += 1
        if indeks < len(baris) and baris[indeks].upper().strip(" :") in _MATA_UANG:
            indeks += 1
        if indeks >= len(baris):
            return None
        sisa = baris[indeks]
    nilai = _nominal(sisa)
    return (nilai, indeks) if nilai is not None else None


def _kolom_nominal(baris: list[str], indeks: int) -> Decimal | None:
    """Pasangkan label dan nominal saat OCR menyajikan tiap kolom berurutan."""
    def label_kolom(isi):
        return isi.endswith(":") and _sisa_label(isi, _BARIS_FINANSIAL) is not None

    if not label_kolom(baris[indeks]):
        return None
    awal, akhir = indeks, indeks + 1
    while awal > 0 and label_kolom(baris[awal - 1]):
        awal -= 1
    while akhir < len(baris) and label_kolom(baris[akhir]):
        akhir += 1
    banyak = akhir - awal
    if banyak < 2 or len(baris) < akhir + banyak:
        return None
    nominal = [_nominal(isi) for isi in baris[akhir:akhir + banyak]]
    return nominal[indeks - awal] if all(nilai is not None for nilai in nominal) else None


def _cek_pembulatan(baris: list[str], indeks: int, awal: Decimal) -> Decimal | None:
    i = indeks + 1
    if i >= len(baris) or (sisa := _sisa_label(baris[i], _PENYESUAIAN)) is None:
        return awal
    hasil = _nominal_berikutnya(baris, i, sisa)
    if hasil is None:
        return None
    perubahan, indeks_perubahan = hasil
    if perubahan == 0:
        return awal
    if indeks_perubahan + 1 >= len(baris):
        return None
    hasil = _nominal_berikutnya(baris, indeks_perubahan + 1, baris[indeks_perubahan + 1])
    return hasil[0] if hasil and hasil[0] == awal + perubahan else None


def _total_struk(struk: _Struk) -> str | None:
    prioritas = (_TOTAL_BULAT, _TOTAL_AKHIR, _TOTAL_BIASA)
    kandidat = [set() for _ in prioritas]
    for indeks, isi in enumerate(struk.baris):
        if _sisa_label(isi, ("GST SUMMARY", "TAX SUMMARY")) is not None and any(kandidat):
            break
        for kelompok, label in zip(kandidat, prioritas):
            sisa = _sisa_label(isi, label)
            if sisa is None:
                continue
            hasil = _nominal_berikutnya(struk.baris, indeks, sisa)
            nilai = None
            if hasil is not None:
                nilai, indeks_nilai = hasil
                if label is _TOTAL_BIASA:
                    nilai = _cek_pembulatan(struk.baris, indeks_nilai, nilai)
            elif not sisa:
                nilai = _kolom_nominal(struk.baris, indeks)
            elif sisa.lower().startswith(("rm ", "myr ")):
                # MONEY menjadi kandidat hanya ketika terikat langsung pada label total.
                uang = {_nominal(e.text) for e in struk.entitas.get(indeks, ()) if e.label_ == "MONEY"}
                nilai = _pilih(uang - {None})
            if nilai is not None and nilai >= 0:
                kelompok.add(nilai)
            break

    for kelompok in kandidat:
        if kelompok:
            nilai = _pilih(kelompok)
            return f"{nilai.copy_abs():.2f}" if nilai is not None else None
    return None


def ekstrak_nama_toko(teks_struk: str) -> str | None:
    return _nama_struk(_analisis(teks_struk))


def ekstrak_tanggal(teks_struk: str) -> str | None:
    return _tanggal_struk(_analisis(teks_struk))


def ekstrak_total_bayar(teks_struk: str) -> str | None:
    return _total_struk(_analisis(teks_struk))


def ekstrak_struk(teks_struk: str) -> dict[str, str | None]:
    """Gunakan satu hasil pengenalan entitas spaCy untuk ketiga kolom."""
    struk = _analisis(teks_struk)
    return {
        "nama_toko": _nama_struk(struk),
        "tanggal": _tanggal_struk(struk),
        "total_bayar": _total_struk(struk),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Baca satu berkas box SROIE dan cetak hasil ekstraksi dalam JSON."
    )
    parser.add_argument("berkas", help="Lokasi berkas transkripsi dari folder box.")
    args = parser.parse_args()
    try:
        hasil = ekstrak_struk(baca_teks_box(args.berkas))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(hasil, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
