# Draf data uji (dibuat AI 2026-11-22, WAJIB ditinjau manusia)

`data/panduan.json`, `eval/golden_set.csv`, `eval/kalibrasi.csv` berisi DRAF. Semua `kutipan_bukti` tersalin persis dari teks dokumen
(lolos `validate_sets.py`), tapi pertanyaan, jawaban_acuan, dan kategori K1–K7 (ditebak dari kolom `kategori` di sumber.csv:
K1 akun, K2 pengisian SPT, K3 bukti potong/penghasilan, K4 formulir & lampiran, K5 penyampaian, K6 pembetulan & keamanan, K7 luar cakupan)
harus dicek terhadap dokumen dan proposal. Hapus berkas ini setelah ditinjau.

## Baris yang perlu dicek khusus
- **Login (panduan langkah 1, golden D13):** D02 menyebut NIK, D03 menyebut NIK/NPWP 16 digit.
- **Password akun DJP Online lama (golden D16):** D16/D17 bilang cukup reset kata sandi; D14 bilang tetap aktivasi.
- **Unduh bukti potong (golden D03, panduan langkah 3):** D02 lewat eBUPOT > Bukti Potong Saya, D03 lewat Portal Saya > Dokumen Saya.
- **Urutan tombol tanda tangan (panduan langkah 10):** D03 Konfirmasi Tanda Tangan lalu Simpan; D01 kebalikannya.
- **Bagian F induk (panduan langkah 7):** D02 hanya untuk pembetulan; D03 untuk kurang/lebih bayar.
- **Golden D28 (batas waktu, denda Rp100.000, kurang bayar):** dari UU KUP 2007; cek tidak diubah UU HPP (D31).
- **Golden D34 (PTKP):** UU PPh 2008; hanya aturan waktu, bukan nominal PTKP lama.
- **Kutipan yang hanya mendukung sebagian jawaban:** D01 kode billing, D03 BPE, D22 telat+pembetulan, D27 tanda tangan, D17 sertifikat elektronik, D33 TER, D02 BP21.
- **Kalibrasi C01–C15:** dalam cakupan menurut dugaan; pastikan jawabannya memang ada di dokumen.
- Ringkasan panduan (tenggat 31 Maret dari D02) tidak punya kolom sumber.

## Hasil retrieval pertama (draf ini)
c800 k=5: hit rate 0,53, MRR 0,43. Lihat `eval/results/retrieval_summary.csv`.

## Skor manual (2026-11-22)
`eval/results/manual_k*.csv` diisi AI, bukan manusia. Lihat `eval/results/MANUAL_DRAF_AI.md`. Perlu ditinjau/diganti penilai manusia sebelum dipakai di bab hasil.

## Keputusan panduan.json (2026-11-22)
Aturan sumber: dasar utama D02 (terbit 2026-08-24, paling baru); jika D02 terpotong/kurang rinci, pakai D03 (Tata Cara Pelaporan, 2025-12); jika D02 dan D03 beda, yang terbit lebih baru menang, kecuali pemilik proyek sudah mencoba di Coretax.
- Login: ditulis "NIK/NPWP 16 digit" (D03 hlm.4, D13 hlm.10; D02 hlm.26 hanya menyebut NIK 16 digit; bukan kontradiksi untuk orang pribadi).
- Unduh bukti potong (langkah 3): jalur utama eBUPOT > Bukti Potong Saya (D02 hlm.32); jalur alternatif Portal Saya > Dokumen Saya (D03 hlm.5) ditambahkan.
- Tanda tangan (langkah 10): mengikuti D03 hlm.37 (Konfirmasi Tanda Tangan lalu Simpan). D01 hlm.1 menulis urutan sebaliknya; BELUM terselesaikan, cek di Coretax. Teks D02 hlm.75 terpotong di ekstraksi.
