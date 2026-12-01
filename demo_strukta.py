"""Antarmuka Streamlit untuk ekstraksi informasi dari satu struk."""

import streamlit as st

from ekstraksi_struk import ekstrak_struk
from pembaca_struk import normalisasi_teks_struk


_CONTOH = """Kedai Maju Sdn. Bhd.
No. 8, Jalan Maju
DATE: 08 February 2019 14:20

TOTAL RM 38.52
ROUNDING ADJUSTMENT -RM 0.02
TOTAL ROUNDED RM 38.50
CASH RM 50.00
CHANGE RM 11.50"""

st.set_page_config(page_title="Strukta", layout="wide")
st.title("Strukta")
st.write("Ambil nama toko, tanggal transaksi, dan total bayar dari teks struk.")


# Berfungsi untuk menghapus hasil ekstraksi sebelumnya dari panel keluaran
# ketika pengguna mengubah masukan atau menjalankan ekstraksi lagi.
def _hapus_hasil() -> None:
    st.session_state.pop("hasil_struk", None)


# Berfungsi untuk memasukkan contoh struk Kedai Maju ketika tombol Pakai contoh
# diklik dan membersihkan hasil dari masukan sebelumnya.
def _pakai_contoh() -> None:
    st.session_state["teks_struk"] = _CONTOH
    _hapus_hasil()


masukan, keluaran = st.columns((1.1, 0.9), gap="large")
with masukan:
    st.button("Pakai contoh", on_click=_pakai_contoh)
    teks = st.text_area(
        "Teks struk",
        key="teks_struk",
        height=285,
        max_chars=12_000,
        placeholder="Tempel teks satu struk atau isi berkas box SROIE",
        on_change=_hapus_hasil,
    )
    if st.button("Ekstrak data", type="primary"):
        _hapus_hasil()
        teks_struk = normalisasi_teks_struk(teks)
        if not teks_struk.strip():
            st.warning("Masukkan teks struk terlebih dahulu.")
        else:
            try:
                with st.spinner("Membaca informasi struk…"):
                    st.session_state["hasil_struk"] = ekstrak_struk(teks_struk)
            except OSError:
                st.error("Model spaCy belum tersedia. Ikuti petunjuk pemasangan di README.")

with keluaran:
    st.subheader("Hasil ekstraksi")
    hasil = st.session_state.get("hasil_struk")
    if hasil is None:
        st.caption("Hasil akan muncul setelah teks diproses.")
    else:
        for kolom, label in (
            ("nama_toko", "Nama toko"),
            ("tanggal", "Tanggal transaksi"),
            ("total_bayar", "Total bayar (MYR)"),
        ):
            st.markdown(f"**{label}**")
            st.text(hasil[kolom] if hasil[kolom] is not None else "Tidak ditemukan")
        with st.expander("Lihat JSON"):
            st.json(hasil)
