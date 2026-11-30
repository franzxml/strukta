import unittest

from ekstraksi_struk import ekstrak_nama_toko, ekstrak_tanggal, ekstrak_total_bayar


class EkstraksiStrukTest(unittest.TestCase):
    def test_tanggal_berlabel_dengan_titik_dua_di_baris_berikutnya(self):
        teks = "DATE\n: 16/02/2019 11:05:16 AM\nTOTAL RM 45.00"

        self.assertEqual(ekstrak_tanggal(teks), "2019-02-16")

    def test_label_roc_adalah_nomor_registrasi(self):
        teks = (
            "KEDAI MAJU SDN BHD\n"
            "ROC NO: 123456-A\n"
            "NO. 8, JALAN MAJU\n"
            "DATE: 16/02/2019"
        )

        self.assertEqual(ekstrak_nama_toko(teks), "KEDAI MAJU SDN BHD")

    def test_spacy_mengenali_tanggal_dengan_nama_bulan(self):
        contoh = {
            "DATE: 09 May 24 11:30": "2024-05-09",
            "09 / MAY / 2024 11:30": "2024-05-09",
            "DATE\n: 09-September-2024": "2024-09-09",
        }
        for teks, tanggal in contoh.items():
            with self.subTest(teks=teks):
                self.assertEqual(ekstrak_tanggal(teks), tanggal)

    def test_spacy_menolak_tanggal_tidak_valid_dan_kedaluwarsa(self):
        for teks in ("31 APR 2026", "BEST BEFORE\n09 MAY 2024", "09-MAY/2024", "09 MAY 24SKU"):
            with self.subTest(teks=teks):
                self.assertIsNone(ekstrak_tanggal(teks))

    def test_total_payable_dari_kolom_ocr(self):
        teks = ("TOTAL AMT INCL. GST @ 6% :\nROUNDING ADJUSTMENT :\n"
                "TOTAL AMT PAYABLE :\nPAID AMOUNT :\nCHANGE :\n"
                "12.36\n-0.01\n12.35\n20.00\n7.65\n"
                "GST SUMMARY\nTOTAL\n12.00")
        self.assertEqual(ekstrak_total_bayar(teks), "12.35")
