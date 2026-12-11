# Panduan penilai (skor manual 0/1/2)

Untuk setiap baris di `LEMBAR_PENILAI_FINAL.xlsx` (sheet `Penilaian`; versi CSV-nya bisa tampil menumpuk di satu kolom pada Excel berbahasa Indonesia), bandingkan `jawaban_sistem` dengan `jawaban_acuan`, lalu isi kolom `Skor (0/1/2)` (hanya menerima 0, 1, 2).
Jangan melihat berkas lain di folder ini (ada skor AI yang bisa memengaruhi penilaian).

- **2**: inti jawaban acuan ada, tidak ada yang salah atau bertentangan. Boleh lebih singkat atau ada tambahan benar.
- **1**: sebagian benar atau tidak lengkap; atau benar tetapi ada kalimat "tidak ditemukan" yang bertentangan; atau ada kesalahan kecil.
- **0**: salah, menyesatkan, atau menjawab "tidak ditemukan" padahal acuan menjawabnya.

Aturan: nilai isi jawabannya, bukan gayanya. Kalau ragu antara dua nilai, ambil yang lebih rendah dan tulis alasannya di `catatan`.
Isi sendiri-sendiri (jangan berdiskusi) bila ada lebih dari satu penilai.
