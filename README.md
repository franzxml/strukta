# Strukta

Strukta adalah prototipe UAS Pemrosesan Bahasa Alami Kelompok 3. Prototipe ini mengambil nama toko, tanggal transaksi, dan total bayar dari transkripsi struk.

## Menjalankan demo Streamlit

Gunakan Python 3.12, versi yang dipakai untuk pengujian. Jalankan perintah berikut dari terminal di macOS atau Linux.

```sh
git clone https://github.com/franzxml/strukta.git
cd strukta
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run demo_strukta.py --server.address 127.0.0.1
```

Jika repositori sudah diklon, jalankan `git pull` dan ulangi pemasangan paket sebelum membuka demo. Pemasangan mengunduh model spaCy yang ditetapkan di `requirements.txt`. Setelah terpasang, ekstraksi berjalan lokal. Di Windows, gunakan `py -3.12 -m venv .venv` dan aktifkan lingkungan dengan `.venv\Scripts\activate` di Command Prompt.

Buka [Strukta di browser](http://127.0.0.1:8501/). Tempel teks satu struk, tempel seluruh isi satu berkas `.txt` dari folder `box` SROIE, atau pilih **Pakai contoh**. Klik **Ekstrak data**. Jika masukan berbentuk `box`, Strukta mengambil teks setelah delapan angka koordinat setiap baris. Buka **Lihat JSON** untuk melihat hasil terstruktur. Tekan Ctrl+C di terminal untuk menghentikan demo.

## Membaca berkas SROIE lewat terminal

Aktifkan lingkungan Python dan ganti contoh lokasi berikut dengan berkas asli dari folder `box`.

```sh
python ekstraksi_struk.py "box/contoh.txt"
```

Pembaca mengambil teks setelah delapan koordinat di setiap baris UTF-8. Berkas `entities` berisi label acuan untuk evaluasi. Dataset tersedia di [SROIE datasetv2 versi 4 di Kaggle](https://www.kaggle.com/datasets/urbikn/sroie-datasetv2/data).

## Metode ekstraksi

Strukta menjalankan [model pralatih spaCy en_core_web_sm](https://spacy.io/models/en#en_core_web_sm) versi 3.8.0. Komponen NER mengenali kandidat organisasi, tanggal, dan nominal dalam teks. Kode menggabungkan kandidat model dengan posisi baris, label transaksi, serta penguraian token dan angka. Pemilihan hasil menggunakan perbandingan token dan operasi string.

- Nama toko dipilih dari label nama atau kandidat di bagian kepala struk, dengan petunjuk entitas organisasi, alamat, dan akhiran badan usaha.
- Tanggal ditentukan dari label transaksi, tanggal di awal baris, atau kandidat DATE yang dikenali model. Tanggal divalidasi terhadap kalender dan disimpan sebagai YYYY-MM-DD.
- Total bayar ditentukan dari tingkat prioritas label dan nominalnya. Jika transkripsi memisahkan kolom label dan nominal, urutan baris dipakai untuk mencocokkannya. Nilai disimpan sebagai teks desimal dua angka pecahan dalam cakupan MYR.

Model bahasa Inggris ini bersifat umum. Kualitas keluaran bergantung pada variasi format struk dan transkripsinya. Kolom yang tidak dapat ditentukan diisi `null`. Tinjau hasil terhadap struk sebelum menyalinnya ke catatan keuangan.

## Format keluaran

```json
{
  "nama_toko": "Kedai Maju Sdn. Bhd.",
  "tanggal": "2019-02-08",
  "total_bayar": "38.50"
}
```

Objek selalu memuat ketiga kolom. Dari Python, fungsi `ekstrak_struk(teks_struk)` menghasilkan kamus dengan nilai `None` untuk kolom yang kosong.

## Hasil klasifikasi SROIE

Rekap 973 struk memuat kategori sukses, sukses setengah, dan gagal beserta status kecocokan tiap kolom. Bagian evaluasi UAS mencakup 346 struk `test` dan mencatat hasilnya terpisah dari hasil `train` serta satu struk cek perbaikan. [Lihat ringkasan dan daftar per struk](docs/hasil-klasifikasi-sroie.md).

## Uji regresi

```sh
python -m unittest discover -s tests -v
```
