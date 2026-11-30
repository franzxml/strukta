# Strukta

Strukta adalah proyek UAS NLP Kelompok 3 untuk mengambil nama toko, tanggal, dan total bayar dari teks struk.

## Menjalankan demo di browser

Siapkan Git untuk mengunduh repositori dan Python 3.10–3.14 untuk menjalankan demo. Strukta menggunakan NLTK untuk pengelompokan tanggal. Jika `python3` menunjuk ke Python 3.15, gunakan perintah versi yang didukung seperti `python3.12` pada langkah pembuatan lingkungan.

```sh
git clone https://github.com/franzxml/strukta.git
cd strukta
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo_strukta.py
```

Jika repositori sudah diunduh, mulai dari langkah pembuatan lingkungan di folder Strukta. Setelah pemasangan pertama, cukup aktifkan lingkungan lalu jalankan `python demo_strukta.py`.

Buka [Strukta di browser](http://127.0.0.1:8000/) di komputer yang menjalankan demo. Klik **Pakai contoh** untuk mencoba data bawaan atau tempel teks struk yang ingin diperiksa. Klik **Ekstrak data** untuk melihat nama toko, tanggal transaksi, dan total bayar. **Lihat JSON** membuka keluaran terstrukturnya.

Untuk berhenti, tekan Ctrl+C di terminal. Jika port 8000 sedang digunakan, jalankan `python demo_strukta.py --port 8001` dan buka alamat yang tercetak.

## Menghasilkan JSON dari satu struk

Jalankan dari folder Strukta setelah mengaktifkan lingkungan Python.

```sh
python ekstraksi_struk.py "box/contoh.txt"
```

Ganti `box/contoh.txt` dengan lokasi berkas `.txt` dari folder `box`. Perintah membaca transkripsi dan mencetak satu objek JSON. Jika berkas rusak atau tidak dapat dibuka, perintah menampilkan pesan kesalahan.

Untuk memakai ekstraktor dari kode Python, panggil `ekstrak_struk(teks_struk)`. Fungsi mengembalikan kamus berisi tiga kolom. Python memakai `None` untuk nilai yang tidak bisa ditentukan. Saat dikonversi ke JSON, nilai tersebut menjadi `null`.

## Membaca transkripsi SROIE

Pembaca berkas `box` memakai pustaka bawaan Python.

```python
from pembaca_struk import baca_teks_box

teks_struk = baca_teks_box("box/contoh.txt")
print(teks_struk)
```

Ganti `box/contoh.txt` dengan lokasi berkas transkripsi SROIE yang akan dibaca. Setiap baris berisi delapan koordinat yang dipisahkan koma, diikuti teks struk. Fungsi mengembalikan teks dengan urutan baris dan tanda baca yang sama. Jika koordinat tidak valid, pesan kesalahan menyertakan nama berkas dan nomor baris.

Berkas `entities` berisi label acuan untuk evaluasi ekstraksi. Sumber data tersedia di [SROIE datasetv2 di Kaggle](https://www.kaggle.com/datasets/urbikn/sroie-datasetv2/data).

## Format hasil ekstraksi

Setiap struk menghasilkan satu objek JSON dengan tiga kolom. Cakupan awal adalah struk SROIE dari Malaysia, dengan total bayar dalam ringgit Malaysia (MYR).

| Kolom | Tipe | Aturan |
| --- | --- | --- |
| `nama_toko` | string atau `null` | Nama yang terbaca pada struk. Pertahankan huruf dan tanda bacanya, lalu rapikan spasi. |
| `tanggal` | string atau `null` | Tanggal transaksi dalam format `YYYY-MM-DD`. Baca tanggal numerik serta tanggal dengan nama bulan berbahasa Inggris dengan urutan hari, bulan, tahun. Pada cakupan awal, tahun dua digit dibaca sebagai `20YY`. |
| `total_bayar` | string atau `null` | Total akhir yang ditagihkan, dalam MYR. Simpan nilai dengan titik desimal dan dua digit pecahan. Hilangkan simbol mata uang dan pemisah ribuan. |

Ketiga kolom selalu ada. Gunakan `null` untuk kolom yang tidak ditemukan, tidak valid, atau masih memiliki beberapa nilai yang sama kuatnya setelah aturan di atas diterapkan. Nilai `"0.00"` menyatakan total nol yang ditemukan pada struk.

Contoh ilustratif dari teks struk.

```text
TOKO MAJU
08-02-19
TOTAL RM 1,280.50
```

Bentuk keluaran yang diharapkan.

```json
{
  "nama_toko": "TOKO MAJU",
  "tanggal": "2019-02-08",
  "total_bayar": "1280.50"
}
```

Untuk menilai hasil ekstraksi, bandingkan ketiga kolom dengan `company`, `date`, dan `total` di berkas `entities` memakai format yang sama. Berkas `box` menyediakan teks masukan.

## Mengambil total bayar

```python
from ekstraksi_struk import ekstrak_total_bayar

total_bayar = ekstrak_total_bayar("TOTAL RM 1,280.50\nCASH RM 1,300.00")
print(total_bayar)  # 1280.50
```

Fungsi menerima teks yang sudah dibaca oleh `baca_teks_box`. Pencarian memakai label total dan mendahulukan total setelah pembulatan, lalu total akhir seperti `GRAND TOTAL`, lalu `TOTAL` biasa. Nilai dapat muncul pada baris label atau baris berikutnya. Jika hanya ada label total sebelum penyesuaian yang bernilai bukan nol, fungsi mencari angka akhir yang tercetak dan memeriksa kecocokannya dengan penyesuaian. Fungsi menghasilkan `None` jika tidak menemukan total yang meyakinkan atau jika beberapa total pada prioritas tertinggi memiliki nilai berbeda.

## Mengambil tanggal transaksi

```python
from ekstraksi_struk import ekstrak_tanggal

tanggal = ekstrak_tanggal("DATE:\n12-01-19 21:13")
print(tanggal)  # 2019-01-12
```

Fungsi membaca tanggal dalam urutan hari, bulan, dan tahun. Regex mengenali tanggal numerik. [NLTK RegexpParser](https://www.nltk.org/api/nltk.chunk.RegexpParser.html) mengelompokkan token hari, nama bulan berbahasa Inggris, dan tahun menjadi entitas tanggal. Contohnya `09 May 24` menjadi `2024-05-09`. Untuk tanggal dengan pemisah, garis miring, tanda hubung, dan titik didukung. Untuk data SROIE, tahun dua digit dibaca sebagai `20YY`. Jam yang mengikuti tanggal tidak disertakan dalam hasil.

Prioritasnya adalah label khusus seperti `TRANSACTION DATE` atau `INVOICE DATE`, lalu label umum seperti `DATE` atau `TARIKH`, lalu tanggal di awal baris tanpa label. Tanggal berlabel dapat muncul pada baris yang sama atau baris berikutnya, termasuk jika nilai diawali titik dua. Label jatuh tempo, kedaluwarsa, dan cetak dikecualikan. Fungsi mengembalikan `None` jika tanggal pada prioritas tertinggi tidak valid atau memiliki beberapa kandidat berbeda.

## Mengambil nama toko

```python
from ekstraksi_struk import ekstrak_nama_toko

nama_toko = ekstrak_nama_toko("TAX INVOICE\nKedai Maju Sdn. Bhd.\nNo. 8, Jalan Maju")
print(nama_toko)  # Kedai Maju Sdn. Bhd.
```

Fungsi memeriksa hingga 16 baris pertama yang berisi teks dan berhenti saat mencapai penanda transaksi. Label seperti `MERCHANT NAME` atau `NAMA TOKO` mendapat prioritas. Untuk struk tanpa label, fungsi mencari nama yang langsung diikuti alamat, nomor registrasi seperti `ROC NO`, atau kontak. Petunjuk berikutnya adalah akhiran badan usaha seperti `SDN BHD` dan nama yang muncul sendiri di bagian atas struk.

Fungsi merapikan spasi serta mempertahankan ejaan dan tanda baca dari transkripsi. Jika beberapa nama pada prioritas tertinggi berbeda, hasilnya `None`. Perbedaan antara transkripsi dan label acuan dicatat saat evaluasi.
