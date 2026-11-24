"use strict";

const CONTOH = `Kedai Maju Sdn. Bhd.
No. 8, Jalan Maju
DATE: 08-02-19 14:20

TOTAL RM 38.52
ROUNDING ADJUSTMENT -RM 0.02
TOTAL ROUNDED RM 38.50
CASH RM 50.00
CHANGE RM 11.50`;

const form = document.querySelector("#form-struk");
const teks = document.querySelector("#teks-struk");
const pakaiContoh = document.querySelector("#pakai-contoh");
const proses = document.querySelector("#proses");
const panelHasil = document.querySelector("#panel-hasil");
const rincian = document.querySelector("#rincian-json");
const json = document.querySelector("#hasil-json");
const status = document.querySelector("#status");

const kolom = {
  nama_toko: document.querySelector("#hasil-nama"),
  tanggal: document.querySelector("#hasil-tanggal"),
  total_bayar: document.querySelector("#hasil-total"),
};

function tampilkanStatus(pesan, jenis = "") {
  status.textContent = pesan;
  status.dataset.jenis = jenis;
}

function tampilkanHasil(hasil) {
  for (const [kunci, elemen] of Object.entries(kolom)) {
    const nilai = hasil?.[kunci];
    elemen.textContent = nilai ?? (hasil ? "Tidak ditemukan" : "Belum diproses");
    elemen.classList.toggle("belum-ada", nilai == null);
  }
  json.textContent = hasil ? JSON.stringify(hasil, null, 2) : "";
  rincian.hidden = !hasil;
  rincian.open = false;
}

function aturUlangHasil() {
  tampilkanHasil(null);
  tampilkanStatus("Hasil akan muncul setelah teks diproses.");
}

teks.addEventListener("input", aturUlangHasil);

pakaiContoh.addEventListener("click", () => {
  teks.value = CONTOH;
  aturUlangHasil();
  teks.focus();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const masukan = teks.value.trim();
  if (!masukan) {
    tampilkanStatus("Masukkan teks struk.", "gagal");
    teks.focus();
    return;
  }

  teks.readOnly = true;
  pakaiContoh.disabled = true;
  proses.disabled = true;
  panelHasil.setAttribute("aria-busy", "true");
  tampilkanHasil(null);
  tampilkanStatus("Memproses teks struk…");

  try {
    const respons = await fetch("/api/ekstrak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ teks: masukan }),
    });
    const hasil = await respons.json();
    if (!respons.ok) {
      tampilkanStatus(hasil.pesan ?? "Teks tidak dapat diproses.", "gagal");
      return;
    }

    tampilkanHasil(hasil);
    const jumlah = Object.values(hasil).filter((nilai) => nilai !== null).length;
    tampilkanStatus(jumlah ? `${jumlah} dari 3 kolom ditemukan.` : "Informasi transaksi belum ditemukan.");
  } catch {
    tampilkanStatus("Demo Strukta tidak dapat dihubungi. Coba lagi.", "gagal");
  } finally {
    panelHasil.removeAttribute("aria-busy");
    teks.readOnly = false;
    pakaiContoh.disabled = false;
    proses.disabled = false;
  }
});
