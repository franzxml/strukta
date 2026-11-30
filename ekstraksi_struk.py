"""Ekstraksi informasi dari teks struk SROIE."""

import argparse
import json
import re
from datetime import date
from decimal import Decimal
from itertools import islice

from nltk.chunk import RegexpParser
from nltk.tokenize import RegexpTokenizer
from nltk.tree import Tree

from pembaca_struk import baca_teks_box


_LABEL_TOTAL_SETELAH_PEMBULATAN = re.compile(
    r"^(?:TOTAL ROUNDED|ROUND(?:ED| D|'D) TOTAL)(?![A-Z0-9_])"
)
_LABEL_TOTAL_AKHIR = re.compile(
    r"^(?:GRAND TOTAL|AMOUNT (?:PAYABLE|DUE)|TOTAL (?:PAYABLE|DUE|TO PAY|BAYAR)"
    r"|JUMLAH BAYAR|TOTAL SALES\s*\(INCLUSIVE OF GST\))(?![A-Z0-9_])"
)
_LABEL_TOTAL_BIASA = re.compile(r"^TOTAL(?: (?:AMOUNT|AMT))?(?![A-Z0-9_])")
_LABEL_PENYESUAIAN = re.compile(r"^ROUNDING(?: ADJUSTMENT| ADJ)?(?![A-Z0-9_])")

_PENANDA_MYR = frozenset({"RM", "MYR", "(RM)", "(MYR)"})
_NOMINAL = re.compile(
    r"(?P<tanda_awal>[+-])?\s*(?:(?:RM|MYR|\(RM\)|\(MYR\))\s*:?\s*)?"
    r"(?P<tanda_akhir>[+-])?\s*"
    r"(?P<angka>(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{1,2})?)"
)


def _baca_nominal(teks: str) -> Decimal | None:
    cocok = _NOMINAL.fullmatch(teks)
    if cocok is None or (cocok["tanda_awal"] and cocok["tanda_akhir"]):
        return None

    angka = Decimal(cocok["angka"].replace(",", ""))
    tanda = cocok["tanda_awal"] or cocok["tanda_akhir"]
    return angka.copy_negate() if tanda == "-" else angka


def _temukan_nominal(
    baris: list[str], indeks: int, posisi: int = 0
) -> tuple[Decimal, int] | None:
    if indeks >= len(baris):
        return None

    teks = baris[indeks][posisi:].strip(" :=")
    teks = re.sub(r"^\.{2,}", "", teks).strip(" :=")
    if not teks or teks in _PENANDA_MYR:
        indeks += 1
        if indeks < len(baris) and baris[indeks].strip(" :=") in _PENANDA_MYR:
            indeks += 1
        if indeks >= len(baris):
            return None
        teks = baris[indeks]

    nilai = _baca_nominal(teks)
    if nilai is None:
        return None
    return nilai, indeks


def _periksa_penyesuaian_total(
    baris: list[str], indeks_total: int, total_awal: Decimal
) -> Decimal | None:
    indeks = indeks_total + 1
    if indeks >= len(baris):
        return total_awal

    label = _LABEL_PENYESUAIAN.match(baris[indeks])
    if label is None:
        return total_awal

    penyesuaian = _temukan_nominal(baris, indeks, label.end())
    if penyesuaian is None:
        return None

    nilai_penyesuaian, indeks_penyesuaian = penyesuaian
    if not nilai_penyesuaian:
        return total_awal

    hasil = _temukan_nominal(baris, indeks_penyesuaian + 1)
    if hasil is None:
        return None

    total_tercetak, _ = hasil
    if total_tercetak >= 0 and total_tercetak == total_awal + nilai_penyesuaian:
        return total_tercetak
    return None


def ekstrak_total_bayar(teks_struk: str) -> str | None:
    """Ambil total akhir dalam MYR. Kembalikan None jika hasil tidak pasti."""
    baris = [
        " ".join(isi.upper().split())
        for isi in teks_struk.splitlines()
        if isi.strip()
    ]
    total_bulat: set[Decimal] = set()
    total_akhir: set[Decimal] = set()
    total_biasa: set[Decimal] = set()
    pola_label = (
        (_LABEL_TOTAL_SETELAH_PEMBULATAN, total_bulat),
        (_LABEL_TOTAL_AKHIR, total_akhir),
        (_LABEL_TOTAL_BIASA, total_biasa),
    )

    for indeks, isi in enumerate(baris):
        for pola, kelompok in pola_label:
            label = pola.match(isi)
            if label is None:
                continue

            hasil = _temukan_nominal(baris, indeks, label.end())
            if hasil is None:
                break

            nilai, indeks_nilai = hasil
            if nilai < 0:
                break
            if pola is _LABEL_TOTAL_BIASA:
                nilai = _periksa_penyesuaian_total(baris, indeks_nilai, nilai)
            if nilai is not None:
                kelompok.add(nilai)
            break

    for kelompok in (total_bulat, total_akhir, total_biasa):
        if len(kelompok) == 1:
            nilai = next(iter(kelompok))
            return f"{nilai.copy_abs():.2f}"
        if kelompok:
            return None

    return None


_LABEL_TANGGAL = re.compile(
    r"^(?:(?P<transaksi>(?:TRANSACTION|INVOICE|RECEIPT|BILL) DATE"
    r"|(?:TANGGAL|TARIKH) TRANSAKSI)"
    r"|(?P<lain>(?:DUE|EXPIRY|EXPIRATION|PRINT) DATE"
    r"|DATE OF (?:BIRTH|EXPIRY)|DATE (?:DUE|PRINTED)|VALID UNTIL|BEST BEFORE"
    r"|TANGGAL (?:JATUH TEMPO|CETAK)|TARIKH LUPUT)"
    r"|(?:DATE(?:\s*[/&]\s*TIME| TIME)?|TANGGAL|TARIKH)(?=$|\s*[:=.]|\s+[0-9]))\b",
    re.IGNORECASE,
)
_TANGGAL_NUMERIK = re.compile(
    r"[:=]?\s*(?P<hari>[0-9]{1,2})\s*(?P<pemisah>[/.-])\s*(?P<bulan>[0-9]{1,2})"
    r"\s*(?P=pemisah)\s*(?P<tahun>[0-9]{4}|[0-9]{2})(?![\w/-]|\.[0-9])"
)


_NAMA_BULAN = {}
for nomor, nama in enumerate(
    "JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER".split(),
    start=1,
):
    _NAMA_BULAN[nama] = nomor
    _NAMA_BULAN[nama[:3]] = nomor

_TOKEN_TANGGAL = RegexpTokenizer(r"[0-9]+|[A-Za-z]+|[^\s]")
_PENGELOMPOK_TANGGAL = RegexpParser(
    """
    TANGGAL:
      {<ANGKA><BULAN><ANGKA>}
      {<ANGKA><PEMISAH><BULAN><PEMISAH><ANGKA>}
    """
)


def _tanggal_iso(hari: str, bulan: int, tahun: str) -> str | None:
    if len(hari) > 2 or len(tahun) not in (2, 4):
        return None

    angka_tahun = int(tahun) + (2000 if len(tahun) == 2 else 0)
    try:
        return date(angka_tahun, bulan, int(hari)).isoformat()
    except ValueError:
        return None


def _tag_token_tanggal(token: str) -> str:
    if token.isascii() and token.isdecimal():
        return "ANGKA"
    if token.upper() in _NAMA_BULAN:
        return "BULAN"
    if token in {"/", "-", "."}:
        return "PEMISAH"
    return "LAIN"


def _baca_tanggal(teks: str) -> str | None:
    cocok = _TANGGAL_NUMERIK.match(teks)
    if cocok:
        return _tanggal_iso(cocok["hari"], int(cocok["bulan"]), cocok["tahun"])

    teks = teks.lstrip(" :=")
    if not re.match(r"[0-9]", teks):
        return None

    rentang = list(islice(_TOKEN_TANGGAL.span_tokenize(teks), 5))
    tokens = [teks[awal:akhir] for awal, akhir in rentang]
    bertag = [(token, _tag_token_tanggal(token)) for token in tokens]
    if not any(tag == "BULAN" for _, tag in bertag):
        return None

    pertama = _PENGELOMPOK_TANGGAL.parse(bertag)[0]
    if not isinstance(pertama, Tree) or pertama.label() != "TANGGAL":
        return None

    bagian = [token for token, _ in pertama.leaves()]
    akhir = rentang[len(bagian) - 1][1]
    if re.match(r"[\w/-]|\.[0-9]", teks[akhir:]):
        return None
    if len(bagian) == 5:
        if bagian[1] != bagian[3]:
            return None
        bagian = bagian[::2]
    elif any(rentang[i][1] == rentang[i + 1][0] for i in range(2)):
        return None

    hari, bulan, tahun = bagian
    return _tanggal_iso(hari, _NAMA_BULAN[bulan.upper()], tahun)


def ekstrak_tanggal(teks_struk: str) -> str | None:
    """Ambil tanggal transaksi SROIE dalam format YYYY-MM-DD."""
    baris = [" ".join(isi.split()) for isi in teks_struk.splitlines() if isi.strip()]
    tanggal_transaksi: set[str | None] = set()
    tanggal_berlabel: set[str | None] = set()
    tanggal_tanpa_label: set[str | None] = set()
    indeks_terpakai = -1

    for indeks, isi in enumerate(baris):
        if indeks == indeks_terpakai:
            continue

        label = _LABEL_TANGGAL.match(isi)
        if label is None:
            tanggal = _baca_tanggal(isi)
            if tanggal is not None:
                tanggal_tanpa_label.add(tanggal)
            continue

        sisa = isi[label.end():].lstrip(" :=.")
        tanggal = _baca_tanggal(sisa)
        if not sisa and indeks + 1 < len(baris):
            tanggal = _baca_tanggal(baris[indeks + 1])
            if tanggal is not None:
                indeks_terpakai = indeks + 1

        if label["transaksi"]:
            tanggal_transaksi.add(tanggal)
        elif not label["lain"]:
            tanggal_berlabel.add(tanggal)

    for kelompok in (tanggal_transaksi, tanggal_berlabel, tanggal_tanpa_label):
        if kelompok:
            kandidat = kelompok - {None}
            return next(iter(kandidat)) if len(kandidat) == 1 else None

    return None


_LABEL_NAMA_TOKO = re.compile(
    r"^(?:(?:MERCHANT|STORE|SHOP|COMPANY)(?: NAME)?|NAMA (?:TOKO|KEDAI)|SOLD BY)"
    r"(?:\s*[:=]\s*|$)",
    re.IGNORECASE,
)
_JUDUL_STRUK = re.compile(
    r"^(?:(?:(?:SIMPLIFIED )?TAX )?INVOICE|(?:SALES |OFFICIAL )?RECEIPT"
    r"|(?:CASH |SALES )?BILL|CASH|STRUK|KUITANSI|RESIT"
    r"|(?:WELCOME|THANK YOU|TERIMA KASIH)(?:[!.]+)?)$",
    re.IGNORECASE,
)
_BATAS_KEPALA_STRUK = re.compile(
    r"^(?:"
    r"(?:DOCUMENT|DOC|INVOICE|BILL|RECEIPT|TRANSACTION)(?:\s+(?:NO\b|NUMBER\b|ID\b)|\s*#)"
    r"|(?:BILL TO|CASHIER|KASIR|CUSTOMER|PELANGGAN|MEMBER)\b"
    r"|(?:ITEMS?|DESCRIPTION|DESC/ITEM|QTY|QUANTITY|TIME)(?=$|\s*:)"
    r"|(?:SUB ?TOTAL|GRAND TOTAL|TOTAL)(?=$|\s*[:=]|\s+(?:RM\b|MYR\b|[0-9]))"
    r")",
    re.IGNORECASE,
)
_IDENTITAS_TOKO = re.compile(
    r"^(?:"
    r"(?:ALAMAT|ADDRESS|TEL(?:EPHONE)?|TELEFON|PHONE|FAX|E-?MAIL)(?=$|[ :.#])"
    r"|(?:CO(?:MPANY)?[ .]+R[EF]G(?:ISTRATION)?|GST[ .]+(?:ID|NO)"
    r"|SST[ .]+(?:ID|NO)|ROC[ .]+NO|(?:REG|SSM)(?:[ .]+NO)?)(?=$|[ :.#])"
    r"|(?:STORE|SHOP|OUTLET|BRANCH)\s+(?:NO|NUMBER|ID|CODE)(?=$|[ :.#])"
    r"|(?:NO\.?\s+|NO\.\s*|LOT\s+)[0-9]"
    r"|(?:[0-9]+[A-Z]?\s*[,.-]?\s*)?(?:JALAN|JLN\.?|LORONG|PERSIARAN)\s+"
    r"|[0-9]{5}\s+[A-Z]"
    r")",
    re.IGNORECASE,
)
_LANJUTAN_ALAMAT = re.compile(
    r"^(?:TAMAN|KAWASAN|BANDAR|KAMPUNG|SEKSYEN|TINGKAT)\b", re.IGNORECASE
)
_NOMOR_REGISTRASI = re.compile(r"[A-Z]{0,3}[0-9]{6,}(?:-[A-Z0-9]+)?", re.IGNORECASE)
_AKHIR_BADAN_USAHA = re.compile(
    r"\b(?:SDN\.?\s*BHD\.?|SENDIRIAN BERHAD|BERHAD|ENTERPRISE|TRADING|PLT)$",
    re.IGNORECASE,
)


def _baris_identitas_toko(teks: str) -> bool:
    teks = teks.lstrip("( ").rstrip(") ")
    return bool(_IDENTITAS_TOKO.match(teks) or _NOMOR_REGISTRASI.fullmatch(teks))


def _kandidat_nama_toko(teks: str) -> bool:
    return (
        any(huruf.isalpha() for huruf in teks)
        and not _JUDUL_STRUK.fullmatch(teks.strip(" -=*"))
        and not _baris_identitas_toko(teks)
        and not _BATAS_KEPALA_STRUK.match(teks)
        and not _LABEL_TANGGAL.match(teks)
        and not _TANGGAL_NUMERIK.match(teks)
        and not re.search(r"\s[0-9]+\.[0-9]{2}$", teks)
        and not _AKHIR_BADAN_USAHA.fullmatch(teks)
    )


def ekstrak_nama_toko(teks_struk: str) -> str | None:
    """Ambil nama toko dari bagian atas struk tanpa mengubah ejaannya."""
    baris = [" ".join(isi.split()) for isi in teks_struk.splitlines() if isi.strip()]
    kepala = baris[:16]
    eksplisit: set[str] = set()
    dekat_identitas: set[str] = set()
    badan_usaha: set[str] = set()
    nama_di_kepala: set[str] = set()

    for indeks, isi in enumerate(kepala):
        berikutnya = kepala[indeks + 1] if indeks + 1 < len(kepala) else ""
        label = _LABEL_NAMA_TOKO.match(isi)
        if label is not None:
            nama = isi[label.end():] or berikutnya
            if _kandidat_nama_toko(nama):
                eksplisit.add(nama)
            continue

        if (
            _BATAS_KEPALA_STRUK.match(isi)
            or _LABEL_TANGGAL.match(isi)
            or _TANGGAL_NUMERIK.match(isi)
        ):
            break
        if _JUDUL_STRUK.fullmatch(isi.strip(" -=*")):
            if eksplisit or dekat_identitas or badan_usaha:
                break
            continue
        if not _kandidat_nama_toko(isi):
            continue
        if (
            indeks > 0
            and _baris_identitas_toko(kepala[indeks - 1])
            and _LANJUTAN_ALAMAT.match(isi)
        ):
            continue

        nama = isi
        if _AKHIR_BADAN_USAHA.fullmatch(berikutnya):
            nama = f"{isi} {berikutnya}"
            berikutnya = kepala[indeks + 2] if indeks + 2 < len(kepala) else ""

        nama_di_kepala.add(nama)
        if _AKHIR_BADAN_USAHA.search(nama):
            badan_usaha.add(nama)
        if _baris_identitas_toko(berikutnya):
            dekat_identitas.add(nama)

    for kelompok in (eksplisit, dekat_identitas, badan_usaha, nama_di_kepala):
        if kelompok:
            return next(iter(kelompok)) if len(kelompok) == 1 else None
    return None


def ekstrak_struk(teks_struk: str) -> dict[str, str | None]:
    """Gabungkan hasil ekstraksi satu struk dalam tiga kolom."""
    return {
        "nama_toko": ekstrak_nama_toko(teks_struk),
        "tanggal": ekstrak_tanggal(teks_struk),
        "total_bayar": ekstrak_total_bayar(teks_struk),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Baca satu berkas box SROIE dan cetak hasil ekstraksi dalam JSON."
    )
    parser.add_argument("berkas", help="Lokasi berkas transkripsi dari folder box.")
    args = parser.parse_args()

    try:
        teks_struk = baca_teks_box(args.berkas)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(json.dumps(ekstrak_struk(teks_struk), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
