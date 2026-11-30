import unittest

from ekstraksi_struk import ekstrak_nama_toko, ekstrak_tanggal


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
