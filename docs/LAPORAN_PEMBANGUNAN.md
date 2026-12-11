# Laporan Pembangunan Sistem: Asisten SPT Coretax

Dokumen ini merangkum apa yang dibangun, teknologi yang dipakai, perubahan terhadap spesifikasi (SRS/PRD) beserta alasannya, seluruh hasil evaluasi, konfigurasi akhir, keterbatasan, dan pekerjaan yang tersisa. Versi: 2026-12-11 (evaluasi 60 soal dilakukan 22-23 November 2026; pembaruan keluwesan 11 Desember 2026 belum dievaluasi ulang, lihat bagian 9).

## 1. Ringkasan hasil
- Sistem: asisten web berbasis RAG untuk panduan pelaporan SPT Tahunan orang pribadi di Coretax. Menjawab hanya dari dokumen resmi DJP, selalu menampilkan sumber, dan memiliki Mode Panduan langkah demi langkah.
- Konfigurasi yang dievaluasi (23 Nov 2026): embedding `multilingual-e5-base`, pencarian hybrid (embedding + BM25), potongan 800 karakter, 5 potongan per pertanyaan, ambang penolakan τ = 0,838359, prompt sistem dengan aturan 3 yang dilonggarkan, model LLM `deepseek-v4-flash-free`.
- Konfigurasi yang berjalan sekarang (11 Des 2026): sama, kecuali τ = 0,75 (saringan kasar), prompt ditambah aturan 8 untuk pertanyaan umum, salam dibalas langsung, dan model LLM `deepseek-v4.1-flash-free` karena model lama dihapus dari gateway. Pada uji singkat, 10 dari 10 pertanyaan sehari-hari dijawab bersitasi dan 19 dari 20 pertanyaan luar cakupan ditolak. **Angka evaluasi di bawah belum diulang untuk konfigurasi ini.**
- Akurasi manual (skor pemilik proyek, satu penilai): **75,8%** pada 60 pertanyaan (73,6% pada 55 pertanyaan dalam cakupan), naik dari 64,2% pada konfigurasi awal. Target PRD 80% belum tercapai (kurang sekitar 5 poin skor).
- Faithfulness 0,707 dan answer relevancy 0,746 (RAGAS); latensi median 5,3 detik (target ≤ 10 detik); pertanyaan luar cakupan ditolak dengan benar 5 dari 5.
- Seluruh data uji, set kalibrasi, dan isi Mode Panduan masih **draf buatan AI yang belum ditinjau manusia**; skor manual hanya dari satu penilai. Ini keterbatasan utama (lihat bagian 10).

## 2. Tujuan dan cakupan
Membantu wajib pajak orang pribadi memahami cara melaporkan SPT Tahunan di Coretax tanpa mengandalkan jawaban yang dikarang model. Aturan produk: jawaban hanya dari dokumen sumber; tiap jawaban menyertakan sumber yang dikutip; pertanyaan di luar cakupan ditolak dengan arahan ke kanal resmi DJP. Tanpa akun pengguna; satu peran admin (peneliti) untuk melihat rekap. Aplikasi tidak mengisi, menghitung, atau menyampaikan SPT.

## 3. Fitur yang dibangun
| Kode | Fitur |
|---|---|
| F-01 | Tanya jawab RAG: validasi, penyamaran, pencarian, ambang τ, LLM, validasi sitasi `[Sn]`, penyimpanan |
| F-02 | Sumber ditampilkan sebagai tautan (`target="_blank"`, `rel="noopener noreferrer"`) |
| F-03 | Penolakan di luar cakupan: oleh LLM lewat aturan 3 prompt; ambang τ hanya saringan kasar (sejak 11 Des 2026) |
| (baru) | Keluwesan: pertanyaan umum atau pengguna bingung dijawab dengan gambaran alur bersitasi lalu pertanyaan balik (aturan 8); salam dan terima kasih dibalas ramah tanpa pencarian (11 Des 2026) |
| F-04 | Mode Panduan: daftar panduan, langkah berurutan 1..N, tombol Lanjut/Sebelumnya, ringkasan dan daftar periksa |
| F-05 | Pertanyaan kontekstual: "Tanya langkah ini" mengirim konteks langkah aktif |
| F-06 | Penyamaran NIK, email, dan nomor HP sebelum embedding, LLM, dan penyimpanan |
| F-07 | Umpan balik 👍/👎 per jawaban (dapat diubah) |
| F-08 | Riwayat sesi 3 pasang terakhir (tanpa jawaban `not_found`); disimpan di memori/`sessionStorage` |
| F-09 | Pengelolaan basis pengetahuan lewat CLI (`indexing.build_index`, `seed.py`) |
| F-10 | Log dan rekap admin (JSON/CSV) |
| F-11 | Login admin di halaman `/admin` (ditambahkan 22 Nov 2026) |
Tambahan non-fungsional: batas 20 permintaan per menit per IP, format galat seragam, telemetri Chroma dimatikan, pertanyaan asli tidak pernah disimpan atau dicatat di log, materi deploy (nginx, systemd, cadangan, daftar periksa).
Frontend: halaman Tanya Jawab, Mode Panduan (daftar dan stepper), dan Admin; teks antarmuka dari PRD §7.3 di `frontend/src/copy.ts`; desain di `DESIGN.md` (nuansa tenang, krem dan oranye, huruf serif untuk judul, tema terang saja); lolos uji klik di Chromium termasuk lebar 360 px tanpa overflow dan target sentuh ≥ 44 px.

## 4. Teknologi yang dipakai
| Lapisan | Pilihan | Catatan |
|---|---|---|
| Backend | FastAPI + Uvicorn, Pydantic v2, SQLAlchemy 2 + SQLite | pipeline RAG ditulis manual di `backend/app/pipeline.py`, tanpa LangChain/LlamaIndex |
| Vektor | ChromaDB (cosine, `skor = 1 - jarak`) | koleksi `spt_c500`, `spt_c800`, `spt_c1200` |
| Embedding | `intfloat/multilingual-e5-base` (sentence-transformers) | awalan `query:`/`passage:`; diuji juga `BAAI/bge-m3` (tidak dipakai) |
| Pemotongan teks | 500/800/1200 karakter, tumpang tindih 15%, langkah bernomor dijaga utuh | `indexing/chunker.py` |
| Ekstraksi | pdfplumber (PDF), BeautifulSoup + lxml (HTML), Markdown | pembuangan header/footer berulang, deteksi halaman rusak (>20% karakter non-Latin) |
| Pencarian | `hybrid`: peringkat embedding digabung peringkat BM25 (implementasi sendiri) lewat Reciprocal Rank Fusion | parameter standar, tidak disetel ke set uji: k1=1,5, b=0,75, c=60, kandidat 30 |
| LLM | `deepseek-v4.1-flash-free` lewat API kompatibel OpenAI di gateway pihak ketiga (`LLM_PROVIDER=openai`) | TEMPERATURE 0,1, MAX_ANSWER_TOKENS 800; evaluasi memakai pendahulunya `deepseek-v4-flash-free`, yang dihapus gateway pada Desember 2026 |
| Evaluasi | RAGAS 0.3.9 (faithfulness, answer relevancy), Hit Rate@k, MRR@k, skor manual 0/1/2, penilai AI tambahan | versi paket dikunci di `backend/requirements-eval.txt` |
| Frontend | React 18, Vite, TypeScript ketat, Tailwind v4, react-router, react-markdown + rehype-sanitize | `sessionStorage` saja, tanpa `localStorage` |
| Pengujian | pytest (74 tes, tanpa jaringan: FakeLLM dan koleksi Chroma sementara) | uji klik browser dengan Playwright untuk frontend |

## 5. Data dan basis pengetahuan
- 34 dokumen sumber (`data/sumber.csv`, D01-D34); 32 diindeks (D29 dan D30 berprioritas Rendah dilewati). D27 diindeks dari kutipan `D27.md`, bukan PDF utuh 642 halaman. Sebagian teks PDF terpotong saat ekstraksi (mis. D02 hlm. 75).
- Jumlah potongan: c500 = 3.186, c800 = 1.971, c1200 = 1.317.
- Set uji 60 pertanyaan: K1-K6 dalam cakupan (55) dan K7 luar cakupan (5); set kalibrasi 30 pertanyaan (15 dalam dan 15 luar cakupan); `data/panduan.json` (12 langkah). **Semuanya draf buatan AI** (`eval/DRAF_REVIEW.md`). Pembagian K1-K6 per topik adalah tebakan AI: K1 akun, K2 pengisian SPT, K3 bukti potong dan penghasilan, K4 formulir dan lampiran, K5 penyampaian, K6 pembetulan dan keamanan.
- Panduan: dasar utama D02 (terbit 24 Agustus 2026); bila D02 terpotong atau kurang rinci dipakai D03 (Tata Cara Pelaporan, Desember 2025); bila beda, yang lebih baru menang. Pengecekan mekanis menunjukkan 42 kalimat langkah seluruhnya sesuai teks dokumen yang dikutip. Satu titik belum terselesaikan: urutan tombol tanda tangan (D03: Konfirmasi Tanda Tangan lalu Simpan; D01: kebalikannya).

## 6. Alur pemrosesan pertanyaan (F-01)
1. Trim dan validasi (kosong atau lebih dari 1.000 karakter ditolak). 2. Samarkan data pribadi (F-06). 3. Ambil atau buat sesi, simpan pesan tersamar; jika pesan hanya salam atau terima kasih, balas teks ramah tetap dan selesai. 4. Embedding kueri (`query: ` + pertanyaan; bila ada konteks langkah, judul langkah ditambahkan). 5. Ambil `TOP_K` potongan (dense atau hybrid). 6. Bila skor kosinus teratas < τ (0,75; saringan kasar): status `not_found`, LLM tidak dipanggil. 7. Susun prompt dan panggil LLM (satu kali ulang untuk timeout atau galat 5xx). 8. Validasi sitasi `[Sn]`: `answered`, `warning` (sitasi tidak valid), atau `not_found` (LLM menolak). 9. Simpan jawaban dan metrik.
Pada mode hybrid, `skor` tetap kosinus embedding dan potongan teratas menurut embedding selalu ikut, sehingga makna τ tidak berubah.

## 7. Perubahan terhadap SRS/PRD (rinci di `docs/CHANGELOG.md`)
| Tanggal | Perubahan | Alasan dan bukti |
|---|---|---|
| 22 Nov 2026 | Provider LLM `groq`/`fake` ditambah `openai` (URL dasar bebas) | batas gratis Groq (200 ribu token per hari, 8.000 per menit) menghalangi evaluasi |
| 22 Nov 2026 | Ekstraksi HTML: tag inline di-unwrap, menu "Lompat ke isi utama" dibuang | huruf berhias memecah kata (`Direktorat\nJ\nenderal`) dan merusak embedding artikel HTML |
| 22 Nov 2026 | F-03: penolakan LLM dihitung hanya jika frasa muncul di 160 karakter pertama | jawaban benar bersitasi yang diakhiri kalimat hedging ikut kehilangan sumbernya |
| 22 Nov 2026 | F-11 baru: login admin (`/admin`, sesi HMAC 8 jam, 5 percobaan per menit per IP); `X-Admin-Token` lama tetap berlaku | permintaan pemilik proyek |
| 22 Nov 2026 | `RETRIEVAL_MODE=hybrid` (BM25 + embedding, RRF) | 70% poin yang hilang pada skor manual berasal dari potongan jawaban yang tidak terambil; Hit@5 naik 0,545 menjadi 0,691 |
| 22 Nov 2026 | Prompt sistem aturan 3 dilonggarkan (teks lama tersimpan di CHANGELOG) | 6 dari 14 penolakan punya jawabannya di konteks. Hasil: faithfulness 0,526 menjadi 0,707, ditolak 14 menjadi 9, K7 tetap 5/5 |
| 23 Nov 2026 | Uji `BAAI/bge-m3` (Colab T4): tidak dipakai | Hit@5 hybrid terbaik bge-m3 0,636 < e5 hybrid c800 0,691 |
| 11 Des 2026 | τ diturunkan dari 0,838359 ke 0,75 (saringan kasar) | di situs yang dideploy, pertanyaan kasual (skor 0,782) ditolak sebelum LLM dipanggil; tanpa ambang, LLM menolak 20 dari 20 pertanyaan luar cakupan |
| 11 Des 2026 | Prompt sistem aturan 8: pertanyaan umum atau pengguna bingung dijawab dengan gambaran alur lalu tanya balik | permintaan pemilik proyek agar luwes untuk bahasa sehari-hari; aturan serupa ada pada TA pembanding (bagian 9.3) |
| 11 Des 2026 | Salam dan terima kasih dibalas teks ramah tetap (tanpa pencarian, tanpa LLM) | sebelumnya "halo" dijawab "tidak ditemukan" |
| 11 Des 2026 | Model LLM `deepseek-v4-flash-free` diganti `deepseek-v4.1-flash-free` | model lama dihapus dari gateway (`model_not_found`) |
Parameter yang tidak berubah: TEMPERATURE 0,1, HISTORY_TURNS 3, model embedding, rumus metrik, aturan pemilihan konfigurasi. Tidak ada target PRD yang diubah. Catatan: sejak 11 Des 2026 nilai τ tidak lagi mengikuti hasil kalibrasi balanced accuracy (0,838359); nilai itu tetap dicatat sebagai hasil kalibrasi.

## 8. Metodologi evaluasi dan hasil
### 8.1 Metrik dan prosedur
- **Hit Rate@k dan MRR@k** pada 55 pertanyaan dalam cakupan. Potongan relevan = dokumen sama dan (kutipan bukti ternormalisasi termuat, atau ≥ 60% token kutipan ada).
- **Pemilihan ukuran potongan:** Hit@5 tertinggi, seri dengan MRR@5.
- **Kalibrasi τ:** pada 30 pertanyaan kalibrasi, memaksimalkan balanced accuracy; seri memilih τ terendah. Hasil: τ = 0,830904 (c1200, indeks awal) dan 0,838359 (c800, indeks akhir), keduanya TPR = 1,0 dan TNR = 1,0. Pemisahan sempurna ini menandakan pertanyaan luar cakupan di set kalibrasi mudah dibedakan; τ belum teruji pada kasus abu-abu.
- **RAGAS:** faithfulness dan answer relevancy (answer relevancy dengan `strictness=1` karena penyedia menolak banyak kandidat). Baris yang gagal dinilai (NaN) diulang otomatis hingga dua putaran dan tidak pernah dijadikan nol; pada hasil akhir NaN tersisa 0 dari 55.
- **Pemilihan k:** faithfulness tertinggi; seri (selisih < 0,01) memakai akurasi manual, lalu latensi median.
- **Skor manual 0/1/2:** 2 = inti jawaban acuan ada dan tidak ada yang salah; 1 = sebagian benar atau ada kesalahan kecil atau ada kalimat penolakan yang bertentangan; 0 = salah, menyesatkan, atau menolak padahal acuan menjawab. Akurasi = jumlah skor / (2 x jumlah pertanyaan). Baris K7 diisi otomatis (2 jika `not_found`). Dilakukan satu penilai (pemilik proyek) pada lembar tanpa skor lain.
- **Penilai AI:** dibuat hanya untuk membandingkan versi dengan cepat. Dikalibrasi terhadap 54 skor manusia (jawaban dense): sama persis 64,8%, selisih paling banyak 1 poin 100%, Cohen's kappa 0,41, AI rata-rata lebih longgar +0,35 per pertanyaan (kira-kira +17 poin akurasi). Karena itu angkanya **tidak** dilaporkan sebagai akurasi.

### 8.2 Hasil per versi (k=5; Hit/MRR pada 55 soal dalam cakupan)
| Versi | Hit@5 | MRR@5 | Faithfulness | Relevancy | Dijawab / ditolak (dalam cakupan) | Akurasi manual |
|---|---|---|---|---|---|---|
| v1: dense, ekstraksi lama, c1200 | 0,582 | 0,385 | 0,575 | 0,581 | 34 / 21 | 69,2% (skor **AI**, bukan manusia; tidak dipakai sebagai angka resmi) |
| v2: dense, ekstraksi diperbaiki + F-03, c800 | 0,545 | 0,417 | 0,509 | 0,624 | 40 / 15 | 64,2% (manusia; 60,9% dalam cakupan) |
| v3: hybrid, prompt lama, c800 | 0,691 | 0,474 | 0,526 | 0,750 | 41 / 14 | belum dinilai manusia |
| **v4: hybrid + prompt baru (akhir), c800** | **0,691** | **0,474** | **0,707** | 0,746 | **46 / 9** | **75,8%** (manusia; 73,6% dalam cakupan) |
Riwayat awal: jawaban pertama dibuat dengan Groq `gpt-oss-120b` (hanya k=3 selesai); RAGAS k=3 saat itu faithfulness 0,376, tidak sebanding karena model dan penanganan NaN berbeda.

### 8.3 Ukuran potongan dan model embedding (Hit@5 / MRR@5, 55 soal)
| Ukuran | e5 dense | bge-m3 dense | e5 hybrid | bge-m3 hybrid |
|---|---|---|---|---|
| c500 | 0,473 / 0,365 | 0,600 / 0,476 | 0,600 / 0,478 | 0,618 / 0,492 |
| c800 | 0,545 / 0,417 | 0,582 / 0,457 | **0,691 / 0,474** | 0,636 / 0,463 |
| c1200 | 0,545 / 0,384 | 0,582 / 0,499 | 0,673 / 0,487 | 0,636 / 0,536 |
bge-m3 lebih baik pada mode dense, tetapi setelah digabung BM25 keunggulannya hilang. Selisih 0,691 lawan 0,636 setara 3 pertanyaan dari 55, jadi bge-m3 tidak terbukti lebih baik dan tidak sepadan dengan modelnya yang lebih besar (sekitar 2 GB) serta pengulangan kalibrasi dan evaluasi. Hit@k juga naik pada k=3 (c800: dense 0,455 menjadi hybrid 0,582).

### 8.4 Konfigurasi akhir lawan k=3
| k | Faithfulness | Relevancy | Dijawab / ditolak (dalam cakupan) | Latensi median / p90 |
|---|---|---|---|---|
| 3 | 0,563 | 0,670 | 43 / 12 | 3,9 dtk / 14,5 dtk |
| **5** | **0,707** | **0,746** | **46 / 9** | 5,3 dtk / 23,5 dtk |
k=5 terpilih (selisih faithfulness 0,144, jauh di atas ambang seri 0,01). Latensi bervariasi karena gateway gratis kadang lambat.

### 8.5 Rincian akurasi manual konfigurasi akhir
- Per kategori: K1 akun 65%, K2 pengisian SPT 89%, K3 bukti potong 67%, K4 formulir 72%, K5 penyampaian 72%, K6 pembetulan 78%, K7 luar cakupan 100%. K1 dan K3 terlemah, sejalan dengan tumpang tindih dokumen pada topik akun dan bukti potong.
- Sebaran skor (dalam cakupan): 36 bernilai 2, 9 bernilai 1, 10 bernilai 0 (dengan K7: 41/9/10).
- Penyebab 19 jawaban yang tidak bernilai 2: potongan jawaban tidak ada di konteks (8 baris, 15 poin hilang); potongan ada tetapi jawaban kurang tepat atau lengkap (9 baris, 10 poin); potongan ada tetapi LLM menolak (2 baris, 4 poin).
- Pada v2, 25 dari 55 pertanyaan meleset menurut definisi ketat (dokumen harus sama), tetapi 10 di antaranya kutipannya ada di dokumen lain pada top-5. Korpus saling tumpang tindih, sehingga Hit@k menurut definisi SRS cenderung menaksir terlalu rendah.

## 9. Konfigurasi dan pembaruan 11 Desember 2026
### 9.1 Dua konfigurasi
| Pengaturan | Dievaluasi (23 Nov 2026) | Berjalan sekarang (11 Des 2026) |
|---|---|---|
| `RETRIEVAL_MODE`, koleksi, `TOP_K` | hybrid, `spt_c800`, 5 | sama |
| `EMBED_MODEL`, `TEMPERATURE`, `HISTORY_TURNS` | e5-base, 0,1, 3 | sama |
| `SCORE_THRESHOLD` (τ) | 0,838359 (hasil kalibrasi) | 0,75 (saringan kasar) |
| Prompt sistem | aturan 1-7 (aturan 3 dilonggarkan) | ditambah aturan 8 |
| Salam dan terima kasih | diproses seperti pertanyaan | dibalas teks ramah tetap |
| `LLM_MODEL` | `deepseek-v4-flash-free` | `deepseek-v4.1-flash-free` |
| Hasil evaluasi 60 soal | ada (bagian 8) | **belum diulang** |
Rahasia (`LLM_API_KEY`, `ADMIN_TOKEN`, `HF_TOKEN`) hanya di `backend/.env`, tidak pernah di-commit; `.env.example` menjadi acuan. Server yang dideploy perlu disamakan: kode terbaru, `LLM_MODEL=deepseek-v4.1-flash-free`, `SCORE_THRESHOLD=0.75`.

### 9.2 Alasan dan hasil uji pembaruan
Setelah dideploy (`spt.infinitech.site`), pertanyaan sehari-hari seperti "saya mau lapor tapi bingung, gimana cara nya" dijawab "tidak ditemukan". Penyebab: skor kemiripannya 0,782, di bawah τ 0,838359, sehingga LLM tidak pernah dipanggil. Pada set kalibrasi, jarak antara skor dalam cakupan terendah (0,8416) dan luar cakupan tertinggi (0,8351) hanya 0,006, jadi τ hasil kalibrasi terlalu ketat untuk bahasa kasual.
Uji dengan LLM sungguhan (model baru, τ 0,75, aturan 8):
| Kelompok | Hasil |
|---|---|
| 10 pertanyaan sehari-hari ("gimana cara buat spt", "saya gk bisa lapor spt", "bantuin lapor SPT dong", "SPT itu apa sih", dan lain-lain) | 10 dijawab dengan sitasi |
| 3 salam atau terima kasih | 3 dibalas ramah, tanpa pencarian |
| 20 pertanyaan luar cakupan (15 set kalibrasi + 5 K7) | 19 ditolak; 1 (klaim JHT BPJS) menyatakan prosedur klaim tidak ada di sumber lalu memberi sisi pajaknya dari D02 bersitasi |
| 2 pertanyaan spesifik | 2 dijawab dengan sitasi |
Catatan kualitas: dua jawaban kasual kurang pas walau bersumber dari dokumen ("saya gk bisa lapor spt" dijawab mulai dari tahap akhir pelaporan; "saya mau lapor tapi bingung" dijawab dengan informasi Coretax Form), karena potongan yang terambil bukan yang paling cocok. Harga dari τ rendah: pertanyaan luar cakupan sekarang memanggil LLM (beberapa detik dan memakai kuota), tidak lagi ditolak seketika.
**Angka di bagian 8 (75,8%, RAGAS, latensi, K7 5/5) berlaku untuk konfigurasi yang dievaluasi, bukan konfigurasi yang berjalan sekarang.** Jika konfigurasi baru yang dilaporkan di skripsi, jawaban 60 soal, RAGAS, dan skor manual perlu diulang.

### 9.3 TA pembanding (folder `contoh/`)
"Pengembangan Chatbot Kesehatan Mental berbasis Website dengan metode RAG untuk Mahasiswa ITB" (I Dewa Made Manu Pradnyana, 2025). Dibaca: slide lengkap, abstrak, dan bab IV.4 (retrieval, generation, prompt); bab lain belum dibaca.
| Aspek | TA pembanding | Sistem ini |
|---|---|---|
| Sumber pengetahuan | web (scraping) dan buku PDF | 34 dokumen DJP (PDF, HTML) |
| Pencarian | embedding `bge-m3` di Qdrant, pilihan HyDE, reranker Cohere | embedding e5 di Chroma + BM25 (RRF) |
| Ambang skor | tidak ada; LLM yang memutuskan | τ sebagai saringan kasar (0,75) |
| Aturan jawaban | hanya dari konteks; jika tidak ada, balas "Informasi tidak tersedia dalam konteks"; jika pengguna bingung, tanya balik | hanya dari konteks (aturan 1 dan 3); aturan 8 untuk pengguna bingung |
| Pemotongan teks | per subtopik oleh LLM | 500/800/1200 karakter |
| Evaluasi | 100 pertanyaan, RAGAS (context precision/recall, faithfulness, answer relevancy), 2 ahli domain, UAT 12 mahasiswa (SUS 89,17) | 60 pertanyaan, Hit@k/MRR, RAGAS (faithfulness, answer relevancy), skor manual 0/1/2 |
Yang diambil dari TA itu: tidak bergantung pada ambang skor dan aturan tanya balik. Yang belum diambil: HyDE, reranker, metrik context precision/recall, dan penilaian ahli domain.

## 10. Keterbatasan yang perlu dinyatakan
1. Data uji, set kalibrasi, panduan, dan pembagian kategori masih draf AI dan belum ditinjau manusia.
2. Skor manual hanya satu penilai; belum ada kesepakatan antar penilai.
3. Perbaikan (ekstraksi, hybrid, prompt) dipilih dengan melihat hasil pada set uji yang sama dengan yang dinilai; parameter BM25 dan RRF memang tidak disetel, tetapi angka akhir tetap bisa optimistis. Evaluasi pada pertanyaan baru yang belum pernah dilihat akan memberi angka yang lebih adil.
4. Penjawab dan penilai RAGAS adalah model yang sama (kemungkinan skor optimistis).
5. LLM dipanggil lewat gateway pihak ketiga gratis; model, kuota, dan latensinya bisa berubah, dan pertanyaan pengguna (sudah disamarkan) lewat gateway itu.
6. Target PRD akurasi manual ≥ 80% belum tercapai (75,8% pada konfigurasi yang dievaluasi).
7. τ hasil kalibrasi (set terpisah sempurna, TPR dan TNR = 1,0) terbukti terlalu ketat untuk bahasa kasual dan diganti saringan kasar 0,75; penolakan luar cakupan kini bergantung pada kepatuhan LLM terhadap prompt, yang baru diuji pada 20 pertanyaan.
8. Konfigurasi yang berjalan sekarang (τ 0,75, aturan 8, model `deepseek-v4.1-flash-free`) belum dievaluasi pada 60 soal; angka evaluasi berasal dari model yang sudah tidak tersedia.
9. Sebagian PDF terpotong saat ekstraksi, dan korpus tumpang tindih sehingga definisi relevan (dokumen yang sama) bersifat ketat.
10. Urutan tombol tanda tangan di Coretax belum diverifikasi langsung (dokumen sumber saling beda).

## 11. Pekerjaan yang tersisa
- Tinjauan data uji dan panduan oleh manusia; penilai manual kedua (hitung kesepakatan antar penilai).
- Evaluasi ulang 60 soal (jawaban, RAGAS, skor manual) untuk konfigurasi yang berjalan sekarang; `.env.eval` (penilai RAGAS) masih menunjuk model lama.
- Server (`spt.infinitech.site`): pasang kode terbaru dan samakan `.env` (bagian 9.1); jalankan daftar periksa di `deploy/README.md` (NF-06, NF-07, BB-10, BB-11, BB-12); uji BB-06 dan BB-08 di HP sungguhan.
- Kuesioner SUS (PRD: skor > 70, minimal 30 responden).
- Keamanan: ganti kunci dan token yang sempat terlihat dalam proses pengembangan, dan gunakan `ADMIN_TOKEN` panjang dan acak.
- Opsional: HyDE untuk pertanyaan kasual yang potongannya kurang cocok; metrik context precision/recall; penilaian ahli domain; perluasan konteks dengan potongan tetangga. Semuanya dievaluasi pada soal baru yang belum pernah dilihat.

## 12. Lokasi berkas
- Spesifikasi dan perubahan: `docs/PRD.md`, `docs/SRS.md`, `docs/CHANGELOG.md`, `DESIGN.md`, `eval/DRAF_REVIEW.md`.
- Hasil evaluasi terbaru: `eval/results/` (`final_config.json`, `retrieval_summary.csv`, `ragas_k*.csv`, `manual_k5.csv`, `latency.csv`, `answers_k*.jsonl`).
- Hasil per versi untuk perbandingan: `eval/results/baseline_v1`, `baseline_v2_dense`, `hybrid_prompt_v1`, `dense_v2_answers`, `prompt_v2`.
- Pengujian embedding di Colab: `colab/bge_m3_index.ipynb`.
- Menjalankan ulang evaluasi: `python eval/retrieval.py`, `eval/select_chunk.py`, `eval/calibrate.py`, `eval/answers.py`, `eval/ragas_eval.py`, `eval/manual_sheet.py`, `eval/select_k.py`, `eval/latency.py` (RAGAS di lingkungan dengan versi di `backend/requirements-eval.txt`).
