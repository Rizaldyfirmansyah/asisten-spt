# CHANGELOG

## 2026-11-22
- SRS §5.1 `LLM_PROVIDER`: ditambah nilai `groq` (API kompatibel OpenAI, klien `httpx`) dan `fake` (hanya untuk uji/dev). Penyedia dipilih pemilik proyek; model (`LLM_MODEL`) belum ditetapkan.
- SRS §5.1 path relatif (`CHROMA_DIR`, `SQLITE_PATH`) diselesaikan terhadap root repo agar API dan CLI indexing memakai `storage/` yang sama. Nilai default tidak berubah.
- Tidak ada parameter terkunci (embedding, temperature, HISTORY_TURNS, prompt sistem, rumus metrik) yang diubah.

## 2026-11-22: provider `openai` (any OpenAI-compatible API)
SRS §5.1 lists `groq|fake`. Added `LLM_PROVIDER=openai` plus optional `LLM_BASE_URL` (same client as `groq`, different URL).
Reason: free-tier daily limits of Groq blocked the evaluation; the owner chose `deepseek-v4-flash-free` through an OpenAI-compatible gateway for the app, the evaluation answers and the RAGAS judge (answerer = judge, accepted by the owner; must be stated as a limitation). No locked parameter changed.

## 2026-11-22: perbaikan ekstraksi HTML (bukan parameter dikunci)
`indexing/extract.py`: tag inline (`span`, `a`, `b`, dll.) di-unwrap sebelum `get_text`, karena huruf berhias (drop cap) memecah kata menjadi baris sendiri
(`Direktorat\nJ\nenderal\nP\najak`) dan merusak embedding artikel HTML. Teks menu `Lompat ke isi utama` / `Skip to main content` dibuang.
Perbaikan bersifat umum (tidak disesuaikan ke soal uji). Indeks dibangun ulang dan seluruh evaluasi diulang; hasil sebelum perbaikan disimpan di `eval/results/baseline_v1/`.

## 2026-11-22: deteksi penolakan LLM (SRS F-03)
SRS F-03: jawaban yang mengandung frasa `tidak ditemukan pada sumber resmi` di mana pun menjadi `not_found` dengan `sources = []`.
Temuan evaluasi: jawaban benar dan bersitasi yang hanya diakhiri kalimat hedging berfrasa itu ikut dibuang sumbernya, padahal prinsip produk adalah selalu menampilkan sumber.
Perubahan: penolakan dihitung hanya jika frasa muncul di 160 karakter pertama (aturan prompt 3 menyuruh penolakan dibuka dengan frasa itu). Prompt sistem tidak diubah. AC-03.1 tetap lulus.
Disetujui pemilik proyek (2026-11-22).

## 2026-11-22: login admin (F-11, tambahan SRS)
SRS hanya mengenal header `X-Admin-Token`. Ditambahkan `POST /api/admin/login` (kata sandi = `ADMIN_TOKEN`, sesi bertanda tangan HMAC 8 jam, batas 5 percobaan/menit/IP),
`Authorization: Bearer` pada `GET /api/admin/report` (header lama tetap berlaku), dan halaman `/admin` di frontend (rekap, filter tanggal, unduh CSV, keluar).
Tidak ada tabel atau akun baru, dan tidak ada parameter yang dikunci berubah. Disetujui pemilik proyek (2026-11-22). SRS §2 (tabel aktor), F-11, §4.5 dan §4.6 diperbarui.

## 2026-11-22: pencarian hybrid (SRS F-01 langkah 5, tambahan)
Temuan evaluasi: Hit@5 dense hanya 0,545; 70% poin yang hilang pada skor manual berasal dari chunk jawaban yang tidak masuk top-5.
Ditambahkan `RETRIEVAL_MODE=hybrid`: BM25 (implementasi sendiri, tanpa pustaka baru) digabung dengan peringkat embedding lewat Reciprocal Rank Fusion.
Parameter standar dan tidak disetel ke set uji: k1=1,5, b=0,75, c=60, kandidat 30. Skor untuk ambang τ tetap kosinus embedding; kalibrasi τ (0,838359) tidak berubah.
Hasil Hit@5 (c800): dense 0,545, hybrid 0,691. Embedding, TEMPERATURE, prompt, HISTORY_TURNS, dan aturan pemilihan konfigurasi tidak diubah. Disetujui pemilik proyek (2026-11-22).

## 2026-11-22: aturan 3 prompt sistem dilonggarkan (SRS §6.1)
Temuan: pada 6 dari 14 penolakan, chunk yang memuat jawabannya sudah ada di konteks, tetapi model tetap menjawab "tidak ditemukan" karena aturan 3 ("Jika konteks tidak cukup...") terlalu mudah terpicu.
Teks asli aturan 3 (sebelum perubahan, tersimpan di sini):
> 3. Jika konteks tidak cukup untuk menjawab, jawab persis: "Maaf, informasi tersebut tidak ditemukan pada sumber resmi yang menjadi acuan asisten ini." lalu sarankan menghubungi Kring Pajak 1500200, live chat di pajak.go.id, atau kantor pajak terdekat. Jangan menebak.

Teks baru: penolakan baku hanya jika konteks sama sekali tidak memuat informasi yang berkaitan; jika konteks memuat jawaban (termasuk ya/tidak yang terbaca dari aturan atau langkah tertulis) atau sebagian jawaban, jawab bagian itu dengan sitasi tanpa kalimat penolakan baku.
Aturan lain (1, 2, 4-7) tidak diubah. Pengaman: pertanyaan luar cakupan (K7) harus tetap `not_found` dan faithfulness RAGAS dipantau; jika turun jauh, perubahan dibatalkan. Disetujui pemilik proyek (2026-11-22).

Hasil pengaman (hybrid, c800, k=5), 2026-11-23: faithfulness RAGAS 0,526 -> 0,707; answer relevancy 0,750 -> 0,746; pertanyaan dalam cakupan yang ditolak 14 -> 9 dari 55; K7 tetap 5/5 `not_found`. Perubahan dipertahankan.
Konfigurasi akhir: `RETRIEVAL_MODE=hybrid`, `spt_c800`, `TOP_K=5`, `SCORE_THRESHOLD=0.838359` (k=5 unggul dari k=3: faithfulness 0,707 vs 0,563).

## 2026-11-23: uji embedding bge-m3 (tidak diterapkan)
Indeks `BAAI/bge-m3` dibangun di Colab (T4) untuk c500/c800/c1200 dan diukur dense dan hybrid. Hit@5 hybrid terbaiknya 0,636 (c800 dan c1200), lebih rendah dari e5-base hybrid c800 (0,691). `multilingual-e5-base` dipertahankan.
Perubahan kode yang tersisa dari uji ini: `E5Embedder` hanya memakai awalan `query:`/`passage:` untuk model e5. Tidak mengubah perilaku untuk e5.

## 2026-11-23: hasil akurasi manual konfigurasi akhir
Akurasi manual (skor pemilik proyek, 1 penilai): 75,8% pada 60 soal (73,6% pada 55 soal dalam cakupan), naik dari 64,2% pada konfigurasi dense awal. Target PRD 80% belum tercapai; tidak ada target yang diubah.

## 2026-12-11: keluwesan untuk pertanyaan sehari-hari
Temuan di situs yang sudah dideploy: pertanyaan kasual ("saya mau lapor tapi bingung, gimana cara nya", skor 0,782) ditolak oleh ambang τ = 0,838359 sebelum LLM dipanggil.
1. `SCORE_THRESHOLD` diturunkan ke 0,75 (saringan kasar). Dasar: dengan ambang dimatikan, LLM menolak 20 dari 20 pertanyaan luar cakupan (model lama) lewat aturan 3.
2. Prompt sistem ditambah aturan 8: pertanyaan umum atau pengguna bingung tidak ditolak; beri gambaran alur dari konteks bersitasi lalu tanya balik. Terinspirasi aturan serupa pada TA pembanding (chatbot kesehatan mental ITB, 2025).
3. Salam/terima kasih murni dibalas teks ramah tetap tanpa pencarian dan tanpa LLM (`smalltalk_reply`).
4. Model LLM: `deepseek-v4-flash-free` dihapus dari gateway (galat `model_not_found`); diganti `deepseek-v4.1-flash-free`. Evaluasi sebelumnya (75,8% dan lain-lain) memakai model lama dan konfigurasi τ lama.
Uji dengan model baru: 10 dari 10 pertanyaan sehari-hari dijawab bersitasi; salam dibalas; 19 dari 20 pertanyaan luar cakupan ditolak. Satu yang dijawab (klaim JHT BPJS) menyatakan prosedur klaim tidak ada di sumber lalu memberi sisi pajaknya dari D02 dengan sitasi.
Belum diulang: evaluasi 60 soal (RAGAS, skor manual) dengan model dan aturan baru.
