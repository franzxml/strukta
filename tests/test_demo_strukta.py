from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest


class DemoStruktaTest(unittest.TestCase):
    def test_ekstrak_isi_berkas_box_yang_ditempel(self):
        demo = Path(__file__).resolve().parents[1] / "demo_strukta.py"
        app = AppTest.from_file(str(demo)).run()
        app.text_area[0].set_value(
            "10,10,130,10,130,20,10,20,KEDAI MAJU SDN BHD\n"
            "10,30,130,30,130,40,10,40,DATE: 15/01/2019\n"
            "10,50,110,50,110,60,10,60,TOTAL:\n"
            "160,50,200,50,200,60,160,60,193.00"
        ).run()
        next(button for button in app.button if button.label == "Ekstrak data").click().run()

        self.assertFalse(app.exception)
        self.assertEqual(
            app.session_state["hasil_struk"],
            {
                "nama_toko": "KEDAI MAJU SDN BHD",
                "tanggal": "2019-01-15",
                "total_bayar": "193.00",
            },
        )
