# PRD — Asisten SPT Coretax

> Product Requirements Document · Versi 1.0 · 2026
> Proyek skripsi: *Asisten Panduan Pelaporan SPT Tahunan Orang Pribadi pada Coretax Berbasis Retrieval-Augmented Generation*
> Pemilik: Moh Azis Rosyid Muzaky (21533474), Teknik Informatika, Universitas Muhammadiyah Ponorogo
> Dokumen terkait: `docs/SRS.md` (spesifikasi teknis), `data/sumber.csv` (daftar dokumen sumber)

---

## 1. Ringkasan

**Asisten SPT Coretax** adalah aplikasi web yang membantu wajib pajak orang pribadi memahami cara melaporkan SPT Tahunan PPh melalui Coretax DJP. Asisten menjawab pertanyaan dalam bahasa sehari-hari **hanya berdasarkan dokumen resmi DJP**, selalu menampilkan sumbernya, dan menyediakan **mode panduan langkah demi langkah** sebagai pengganti fitur panduan pengisian yang tidak tersedia di Coretax.

Asisten **tidak** terhubung ke Coretax, **tidak** mengisi atau mengirim SPT, dan **tidak** menyimpan data pribadi.

## 2. Latar Masalah

- Mulai 2026 seluruh pelaporan SPT Tahunan dilakukan melalui Coretax, menggantikan DJP Online.
- Coretax tidak menyediakan fitur pelaporan SPT dengan panduan (DJP Online dulu punya panduan 18 langkah untuk 1770 S).
- Informasi resmi tersebar di banyak artikel, halaman Coretaxpedia, salindia PDF, pengumuman, dan peraturan.
- Banyak wajib pajak kebingungan, salah isi (misalnya bukti potong terhapus), atau harus datang ke kantor pajak saat menjelang batas waktu.
- Chatbot pajak yang sudah ada fokus pada tanya jawab regulasi, bukan panduan prosedural pelaporan di Coretax.

Rujukan lengkap ada pada BAB 1 proposal.

## 3. Tujuan dan Non-Tujuan

### 3.1 Tujuan
| ID | Tujuan |
|---|---|
| G-1 | Wajib pajak mendapat jawaban prosedural tentang pelaporan SPT Tahunan OP di Coretax dalam bahasa sehari-hari. |
| G-2 | Setiap jawaban dapat ditelusuri ke dokumen resmi sehingga pengguna bisa memverifikasi sendiri. |
| G-3 | Pelapor perdana dapat mengikuti alur pelaporan dari awal sampai bukti penerimaan secara bertahap. |
| G-4 | Sistem menolak dengan jujur pertanyaan yang tidak didukung sumber, bukan mengarang jawaban. |
| G-5 | Sistem dapat dievaluasi secara terukur untuk kebutuhan skripsi (lihat §9). |

### 3.2 Non-Tujuan
- Tidak mengisi, menghitung, atau menyampaikan SPT; tidak login ke akun Coretax pengguna.
- Tidak memberi konsultasi atau nasihat perpajakan personal (misalnya “berapa pajak saya?”).
- Tidak melayani SPT wajib pajak **badan** maupun **SPT Masa**.
- Tidak meminta, menyimpan, atau memproses data pribadi (NIK, NPWP, kata sandi, kode otorisasi).
- Tidak menyediakan akun pengguna, riwayat lintas perangkat, atau notifikasi.
- Bukan layanan resmi DJP dan tidak boleh tampil seolah-olah layanan resmi.

## 4. Pengguna Sasaran

| Persona | Gambaran | Kebutuhan utama | Frustrasi saat ini |
|---|---|---|---|
| **P1 — Karyawan pelapor perdana** | Penghasilan hanya dari pemberi kerja, bukti potong A1/A2 sudah *prepopulated*, belum pernah memakai Coretax | Urutan langkah yang jelas dari aktivasi akun sampai bukti penerimaan | Bingung istilah (Posting SPT, Kode Otorisasi), tidak tahu bagian mana yang harus diisi |
| **P2 — Wajib pajak non-karyawan** | Pekerja bebas atau pelaku usaha kecil | Jawaban cepat untuk pertanyaan spesifik beserta rujukan resmi | Harus membuka banyak PDF salindia |
| **P3 — Admin (peneliti)** | Mengelola dokumen sumber dan mengevaluasi sistem | Menambah dokumen tanpa ubah kode, melihat log dan umpan balik | — |

Fokus utama MVP: **P1**. P2 dilayani lewat mode tanya jawab.

## 5. Cerita Pengguna dan Kriteria Penerimaan

Prioritas: **M** = Must (wajib untuk skripsi), **S** = Should, **C** = Could.

| ID | Cerita | Prio | Kriteria penerimaan (ringkas) | Kebutuhan SRS |
|---|---|---|---|---|
| US-01 | Sebagai wajib pajak, saya ingin bertanya dengan bahasa sehari-hari agar tidak perlu membaca banyak dokumen. | M | Diberikan pertanyaan relevan, ketika dikirim, maka jawaban bernomor tampil ≤ 10 detik (median) dengan minimal satu sumber. | F-01 |
| US-02 | Sebagai wajib pajak, saya ingin melihat sumber resmi setiap jawaban agar yakin jawabannya benar. | M | Setiap jawaban berstatus `answered` menampilkan daftar sumber (judul + tautan) yang bisa dibuka di tab baru. | F-02 |
| US-03 | Sebagai wajib pajak, saya ingin diberi tahu dengan jujur bila informasi tidak tersedia agar tidak tersesat. | M | Pertanyaan di luar cakupan menghasilkan pesan baku “tidak ditemukan” + kanal resmi DJP, tanpa jawaban karangan. | F-03 |
| US-04 | Sebagai pelapor perdana, saya ingin mengikuti panduan langkah demi langkah agar tahu urutannya. | M | Panduan menampilkan langkah ke-*n* dari total, isi langkah, tautan sumber, serta tombol Sebelumnya/Lanjut. | F-04 |
| US-05 | Sebagai pelapor perdana, saya ingin bertanya di tengah langkah tanpa kehilangan posisi. | M | Tombol “Tanya langkah ini” membuka kolom tanya; jawaban memakai konteks langkah aktif; posisi langkah tidak berubah. | F-05 |
| US-06 | Sebagai wajib pajak, saya ingin data pribadi yang terlanjur saya ketik disamarkan agar tidak bocor. | M | Angka 15–16 digit, email, dan nomor HP diganti penanda sebelum dikirim ke LLM dan sebelum disimpan; pengguna melihat pemberitahuan. | F-06 |
| US-07 | Sebagai wajib pajak, saya ingin memberi tanda membantu/tidak agar asisten bisa diperbaiki. | S | Tombol 👍/👎 pada tiap jawaban; pilihan tersimpan; tombol menunjukkan status terpilih. | F-07 |
| US-08 | Sebagai wajib pajak, saya ingin pertanyaan lanjutan saya dipahami tanpa mengulang konteks. | S | Pertanyaan seperti “kalau sudah, lalu apa?” dijawab dengan memperhitungkan 3 giliran terakhir dalam sesi. | F-08 |
| US-09 | Sebagai admin, saya ingin menambah dokumen lalu mengindeks ulang agar basis pengetahuan mutakhir. | M | Menjalankan satu perintah CLI memperbarui indeks; dokumen baru dapat ditemukan lewat pertanyaan. | F-09 |
| US-10 | Sebagai admin, saya ingin melihat rekap log dan umpan balik agar bisa mengevaluasi sistem. | S | Endpoint admin bertoken mengembalikan rekap JSON/CSV (jumlah per status, latensi median/p90, sumber teratas, rasio umpan balik). | F-10 |
| US-11 | Sebagai wajib pajak baru, saya ingin melihat contoh pertanyaan agar tahu cara memulai. | C | Halaman tanya jawab menampilkan 3–4 contoh pertanyaan yang bisa diklik. | F-01 |

## 6. Cakupan Rilis

| Fitur | MVP (skripsi) | Nanti |
|---|---|---|
| Tanya jawab RAG + rujukan sumber | ✅ | Pencarian hibrida (BM25 + vektor), *reranker* |
| Penolakan berbasis ambang τ | ✅ | — |
| Mode panduan | ✅ 1 panduan: **SPT Tahunan OP Karyawan** | Panduan non-karyawan, pembetulan SPT, Coretax Form |
| Pertanyaan kontekstual di dalam panduan | ✅ | — |
| Penyamaran data pribadi | ✅ NIK/NPWP, email, nomor HP | Pola tambahan |
| Umpan balik 👍/👎 | ✅ | Komentar terbuka di UI |
| Rekap admin | ✅ endpoint + CSV | Dasbor admin |
| Analisis tangkapan layar galat Coretax | ❌ | LLM multimodal |
| Akun pengguna / riwayat permanen | ❌ | ❌ (sengaja tidak) |

## 7. Pengalaman Pengguna

### 7.1 Prinsip
1. **Jujur lebih dulu.** Lebih baik menolak daripada menebak.
2. **Sumber selalu terlihat.** Pengguna harus bisa memeriksa sendiri.
3. **Ringkas dan bernomor.** Jawaban prosedural ditulis sebagai langkah 1, 2, 3.
4. **Tanpa hambatan.** Tanpa login, tanpa formulir, langsung bertanya.
5. **Ramah ponsel.** Mayoritas pengguna membuka dari HP.

### 7.2 Alur Utama
**Alur A — Tanya jawab**
1. Pengguna membuka situs → membaca penafian → mengetik pertanyaan atau mengklik contoh.
2. Indikator “Asisten sedang menulis…” tampil.
3. Jawaban bernomor tampil dengan penanda [S1], [S2] dan daftar sumber di bawahnya.
4. Jika tidak ditemukan → pesan baku + kanal resmi.
5. Pengguna memberi 👍/👎 atau bertanya lanjutan.

**Alur B — Mode panduan**
1. Pengguna memilih tab **Mode Panduan** → memilih “SPT Tahunan OP Karyawan”.
2. Langkah 1 tampil: judul, isi, tautan sumber, penanda kemajuan “Langkah 1 dari N”.
3. Pengguna menekan **Lanjut / Sebelumnya**, atau **Tanya langkah ini** untuk bertanya dengan konteks langkah aktif.
4. Setelah langkah terakhir: ringkasan dan daftar periksa akhir.

### 7.3 Teks Antarmuka Baku (wajib dipakai apa adanya)
| Kunci | Teks |
|---|---|
| Penafian | Asisten ini bukan layanan resmi Direktorat Jenderal Pajak dan tidak memberikan nasihat perpajakan. Jangan memasukkan NIK, NPWP, kata sandi, atau kode otorisasi. |
| Tidak ditemukan | Maaf, informasi tersebut tidak ditemukan pada dokumen resmi yang menjadi sumber asisten ini. Silakan hubungi kanal resmi DJP: Kring Pajak 1500200, *live chat* di pajak.go.id, atau kantor pajak terdekat. |
| Peringatan sitasi | Catatan: sebagian isi jawaban ini tidak dapat dipastikan sumbernya. Periksa kembali pada dokumen resmi yang tercantum. |
| Data disamarkan | Sebagian data pribadi pada pertanyaanmu telah disamarkan secara otomatis dan tidak disimpan. |
| Galat layanan | Layanan sedang tidak dapat menjawab. Silakan coba beberapa saat lagi. |
| Terlalu banyak permintaan | Terlalu banyak pertanyaan dalam waktu singkat. Tunggu sebentar lalu coba lagi. |
| Validasi kosong | Pertanyaan tidak boleh kosong. |
| Validasi panjang | Pertanyaan maksimal 1.000 karakter. |
| Placeholder input | Tulis pertanyaan seputar pelaporan SPT Tahunan di Coretax… |

### 7.4 Contoh Pertanyaan (ditampilkan di halaman awal)
- Bagaimana cara membuat konsep SPT di Coretax?
- Apa itu Kode Otorisasi DJP dan bagaimana cara membuatnya?
- Kenapa muncul peringatan “data bukti potong baru ditemukan”?
- Bagaimana cara membetulkan SPT yang sudah dilaporkan?

## 8. Prinsip Konten

- Basis pengetahuan **hanya** dokumen publik resmi (DJP, Kemenkeu, peraturan perundang-undangan). Sumber pihak ketiga (portal berita, konsultan, blog) **tidak** dimasukkan.
- Isi **mode panduan disusun manual oleh peneliti** dari dokumen resmi. Setiap langkah wajib punya `sumber_id`. LLM tidak boleh membangkitkan isi langkah.
- Setiap sumber mencatat tanggal akses dan ditampilkan ke pengguna.

## 9. Metrik Keberhasilan

| Metrik | Target | Diukur pada |
|---|---|---|
| Hit Rate@5 | ≥ 0,80 | Ukuran *chunk* terbaik, 55 pertanyaan dalam cakupan |
| Faithfulness (RAGAS) | ≥ 0,80 | Konfigurasi akhir, 55 pertanyaan dalam cakupan |
| Answer relevancy (RAGAS) | ≥ 0,70 | Konfigurasi akhir, 55 pertanyaan dalam cakupan |
| Akurasi manual (rubrik 0–2) | ≥ 80% | Konfigurasi akhir, 60 pertanyaan uji |
| Median waktu respons | ≤ 10 detik | Konfigurasi akhir |
| Skor SUS rata-rata | > 70 | Minimal 30 responden |
| Skenario black box BB-01–BB-12 | 12/12 lulus | Prototipe yang di-*deploy* |

## 10. Ketergantungan

| Ketergantungan | Status | Pemilik |
|---|---|---|
| Kunci API LLM + pilihan model | Belum diputuskan | Peneliti + pembimbing |
| VPS (2 vCPU, RAM ≥ 4 GB) dan domain | Belum ada | Peneliti |
| Dokumen sumber (lihat `data/sumber.csv`) | Daftar ada, berkas belum diunduh | Peneliti |
| Isi `data/panduan.json` | Belum disusun | Peneliti (manual dari D02, D03, D14–D20) |
| Set uji (60) dan set kalibrasi (30) | Belum disusun | Peneliti |

## 11. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Dokumen DJP berubah setelah tanggal pengumpulan | Jawaban usang | Simpan tanggal akses, tampilkan di sumber, indeks ulang |
| Halusinasi LLM | Jawaban keliru | Ambang τ, *prompt* ketat, validasi sitasi, *temperature* 0,1 |
| Data pribadi terkirim ke LLM | Pelanggaran privasi | Penyamaran sebelum LLM dan sebelum log, uji BB-04 |
| *Prompt injection* lewat pertanyaan | Asisten keluar jalur | Aturan anti-injeksi di *prompt* sistem, konteks diberi pembatas jelas |
| PDF salindia sulit diekstraksi (font rusak) | Konten hilang dari indeks | Laporan ekstraksi per dokumen, perbaikan manual/OCR, versi `.md` hasil koreksi |
| Biaya/kuota API | Layanan berhenti saat uji | Batas token jawaban, *rate limit*, pemantauan |
| Responden < 30 | Analisis SUS lemah | Sebar lebih awal ke beberapa komunitas |
| Pengguna mengira layanan resmi | Salah ekspektasi | Penafian di semua halaman |

## 12. Rencana Rilis (selaras Tabel 3.12 proposal)

| Bulan | Tonggak |
|---|---|
| B1–B2 | Dokumen sumber terkumpul; set uji 60 dan set kalibrasi 30 tersusun; `panduan.json` tersusun |
| B2 | Rancangan final; repositori dan kerangka proyek siap |
| B3 | Indexing + API tanya jawab berjalan (M1–M2 di SRS §13) |
| B4 | Mode panduan + frontend lengkap; eksperimen konfigurasi (M3–M5) |
| B5 | Black box 12/12; *deploy*; kuesioner disebar (M6) |
| B5–B6 | Analisis hasil dan penulisan BAB 4–5 |

## 13. Pertanyaan Terbuka

1. Model dan penyedia LLM yang dipakai (keputusan bersama pembimbing).
2. Apakah NF-07 (keamanan) dan kolom `status` pada tabel `pesan` ditambahkan ke proposal (Tabel 3.4 dan 3.7)?
3. Nama domain dan penyedia VPS.

## 14. Glosarium

| Istilah | Arti |
|---|---|
| RAG | *Retrieval-Augmented Generation*: LLM menjawab berdasarkan potongan dokumen hasil penelusuran |
| Chunk | Potongan teks dokumen sumber yang diindeks |
| τ (tau) | Ambang skor kemiripan; di bawahnya sistem menyatakan informasi tidak ditemukan |
| Set uji | 60 pertanyaan berlabel (K1–K7) untuk evaluasi |
| Set kalibrasi | 30 pertanyaan terpisah (15 dalam + 15 luar cakupan) khusus untuk menentukan τ |
| Konfigurasi akhir | Ukuran *chunk* terbaik + nilai *k* terpilih |
| Kode Otorisasi DJP | Sarana tanda tangan elektronik di Coretax, dibuat dengan *passphrase* |
