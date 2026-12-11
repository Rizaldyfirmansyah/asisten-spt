# Catatan skor manual

- Skor manual pada versi lama (sebelum perbaikan ekstraksi dan F-03) pernah diisi oleh asisten AI, BUKAN manusia. Berkasnya ada di
  `eval/results/v1_answers_backup/manual_k3.csv` dan `manual_k5.csv`. Jawaban yang dinilai berasal dari indeks lama, jadi skor itu tidak berlaku untuk hasil terbaru.
- Lembar saat ini (`manual_k3.csv`, `manual_k5.csv`) belum terisi (kecuali baris K7 otomatis).
- Untuk penilai manusia: pakai `lembar_penilai_k5.csv` (jawaban versi terbaru, tanpa skor AI) dan `PANDUAN_PENILAI.md`.
- Jangan menulis skor AI sebagai penilaian manusia di skripsi.

## Pembaruan (2026-11-22, 20:2x)
`manual_k5.csv` (jawaban terbaru) sekarang berisi skor dari `lembar_penilai_k5.xlsx` yang diisi pemilik proyek (satu penilai). Baris K7 diisi otomatis oleh skrip.
`manual_k3.csv` belum terisi karena k=3 tidak diperlukan oleh aturan pemilihan k (selisih faithfulness > 0,01).
Satu penilai berarti belum ada kesepakatan antar penilai; sebutkan ini sebagai keterbatasan atau tambahkan penilai kedua.

## Pembaruan final (2026-11-23)
Skor manual konfigurasi akhir (hybrid + prompt baru, k=5) diisi pemilik proyek di `LEMBAR_PENILAI_FINAL.xlsx` (satu penilai) dan dimasukkan ke `manual_k5.csv`. Akurasi: 75,8% (60 soal), 73,6% (55 soal dalam cakupan).
Skor AI lama tidak dipakai untuk angka resmi.
