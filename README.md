# Asisten SPT Coretax

Asisten web berbasis RAG (Retrieval-Augmented Generation) untuk panduan pelaporan SPT Tahunan orang pribadi di Coretax DJP. Proyek skripsi.

Asisten ini bukan layanan resmi Direktorat Jenderal Pajak dan tidak memberikan nasihat perpajakan.

## Apa yang dilakukan aplikasi ini

- **Tanya jawab.** Pengguna bertanya dengan bahasa sehari-hari, sistem mencari potongan dokumen resmi DJP yang relevan, lalu model bahasa menyusun jawaban hanya dari potongan itu. Setiap jawaban menampilkan sumbernya (`[S1]`, `[S2]`) sebagai tautan.
- **Menolak yang di luar cakupan.** Jika jawabannya tidak ada di dokumen, sistem mengatakan tidak ditemukan dan mengarahkan ke kanal resmi DJP.
- **Mode Panduan.** Langkah demi langkah melaporkan SPT (12 langkah), dengan tombol Lanjut/Sebelumnya, ringkasan, daftar periksa, dan tombol "Tanya langkah ini".
- **Privasi.** NIK, email, dan nomor HP disamarkan sebelum pencarian, sebelum dikirim ke model bahasa, dan sebelum disimpan. Tanpa akun pengguna.
- **Umpan balik dan rekap.** Pengguna memberi 👍/👎; admin melihat rekap di halaman `/admin`.

## Cara kerjanya

```
Pertanyaan
  -> validasi dan penyamaran data pribadi
  -> pencarian hybrid: embedding (multilingual-e5-base) + BM25, digabung dengan Reciprocal Rank Fusion
  -> 5 potongan teratas dari ChromaDB
  -> model bahasa menjawab hanya dari potongan itu, dengan penanda sumber
  -> validasi sitasi -> jawaban + daftar sumber
```

Salam dan ucapan terima kasih dibalas langsung tanpa pencarian. Pertanyaan yang skor kemiripannya sangat rendah ditolak tanpa memanggil model bahasa.

## Teknologi

| Bagian | Teknologi |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy + SQLite |
| Pencarian | ChromaDB, sentence-transformers (`intfloat/multilingual-e5-base`), BM25 |
| Model bahasa | penyedia mana pun yang kompatibel dengan API OpenAI (atau Groq) |
| Frontend | React 18, Vite, TypeScript, Tailwind CSS v4 |
| Evaluasi | Hit Rate@k, MRR@k, RAGAS, skor manual 0/1/2 |

Pipeline RAG ditulis manual di `backend/app/pipeline.py`, tanpa LangChain atau LlamaIndex.

## Struktur folder

```
backend/      API (app/), tes (tests/), seeder (scripts/seed.py)
frontend/     antarmuka web
indexing/     ekstraksi dokumen, pemotongan teks, pembuatan indeks
eval/         skrip evaluasi, set uji, dan hasil (eval/results/)
data/         sumber.csv (katalog 34 dokumen), panduan.json (isi Mode Panduan)
deploy/       nginx, systemd, cadangan, panduan deploy
docs/         PRD, SRS, CHANGELOG, LAPORAN_PEMBANGUNAN
colab/        notebook untuk membangun indeks di Google Colab
```

## Prasyarat

- Python 3.12
- Node.js 20 atau lebih baru
- Kunci API model bahasa (kompatibel OpenAI, atau Groq)
- Ruang disk sekitar 3 GB (model embedding dan pustaka)

## Instalasi

### 1. Ambil kode

```bash
git clone https://github.com/Rizaldyfirmansyah/asisten-spt.git
cd asisten-spt
```

### 2. Siapkan dokumen sumber

Dokumen resmi DJP tidak disertakan di repo. Unduh tiap dokumen dari kolom `url` di `data/sumber.csv`, lalu simpan di `data/sumber/` dengan nama sesuai kolom `id`:

```
data/sumber/D01.html
data/sumber/D02.pdf
...
```

Ekstensi yang dikenali: `.md`, `.html`, `.pdf` (jika ada lebih dari satu, urutan prioritasnya seperti itu). Dokumen berprioritas `Rendah` tidak diindeks.

### 3. Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Isi `backend/.env`:

| Variabel | Isi |
|---|---|
| `LLM_PROVIDER` | `openai` (API kompatibel OpenAI) atau `groq` |
| `LLM_BASE_URL` | URL dasar API, misalnya `https://.../v1` (hanya untuk `openai`) |
| `LLM_MODEL` | nama model di penyedia tersebut |
| `LLM_API_KEY` | kunci API |
| `ADMIN_TOKEN` | kata sandi admin; pakai nilai panjang dan acak (`openssl rand -hex 24`). Kosong = halaman admin tertutup |
| `CORS_ORIGINS` | alamat frontend, bawaan `http://localhost:5173` |

Nilai lain sudah sesuai konfigurasi akhir: `RETRIEVAL_MODE=hybrid`, `CHROMA_COLLECTION=spt_c800`, `TOP_K=5`, `SCORE_THRESHOLD=0.75`.

Jangan pernah meng-commit `.env`. Berkas itu sudah ada di `.gitignore`.

### 4. Isi database dan bangun indeks

```bash
python scripts/seed.py                         # dari folder backend: mengisi panduan dan katalog sumber
cd ..
python -m indexing.build_index --size 800      # dari folder utama repo
```

Pembuatan indeks pertama kali mengunduh model embedding (sekitar 1 GB) dan memakan waktu beberapa menit sampai puluhan menit, tergantung mesin. Hasilnya disimpan di `storage/`. Untuk melihat laporan ekstraksi tanpa membuat indeks: `python -m indexing.build_index --report`.

### 5. Jalankan

```bash
# terminal 1
cd backend && source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# terminal 2
cd frontend
npm install
npm run dev
```

Buka `http://localhost:5173`. Halaman admin ada di `http://localhost:5173/admin` (kata sandi = `ADMIN_TOKEN`). Cek backend: `curl http://127.0.0.1:8000/api/health`.

## Tes

```bash
cd backend && source .venv/bin/activate
pytest -q
```

Semua tes berjalan tanpa jaringan (model bahasa tiruan dan indeks sementara).

## Evaluasi

Dijalankan dari folder utama repo setelah indeks tersedia:

```bash
python -m indexing.build_index --all-sizes     # indeks 500, 800, 1200 karakter
python eval/retrieval.py                       # Hit Rate@k dan MRR@k
python eval/select_chunk.py                    # pilih ukuran potongan
python eval/calibrate.py                       # kalibrasi ambang skor
python eval/answers.py                         # jawaban untuk 60 pertanyaan uji (k=3 dan k=5)
python eval/ragas_eval.py                      # faithfulness dan answer relevancy
python eval/manual_sheet.py                    # lembar skor manual
python eval/select_k.py                        # pilih k
python eval/latency.py
```

`ragas_eval.py` memerlukan lingkungan terpisah dengan paket di `backend/requirements-eval.txt` dan berkas `.env.eval` (salin dari `.env.eval.example`, isi model penilai). Hasil evaluasi yang sudah ada tersimpan di `eval/results/`.

## Deploy

Panduan lengkap (VPS, nginx, HTTPS, systemd, cadangan, daftar periksa) ada di `deploy/README.md`. `deploy/hf-space/` berisi layanan embedding opsional untuk server dengan RAM kecil (`EMBED_BACKEND=hf`).

## Dokumentasi

- `docs/PRD.md` dan `docs/SRS.md`: kebutuhan dan spesifikasi.
- `docs/CHANGELOG.md`: setiap perubahan terhadap spesifikasi beserta alasannya.
- `docs/LAPORAN_PEMBANGUNAN.md`: ringkasan sistem, hasil evaluasi tiap versi, konfigurasi akhir, dan keterbatasan.

## Status dan keterbatasan

- Akurasi manual 75,8% pada 60 pertanyaan uji (satu penilai), faithfulness 0,707, answer relevancy 0,746. Angka ini diukur sebelum pembaruan 11 Desember 2026 (ambang skor, aturan untuk pertanyaan umum, pergantian model); konfigurasi sekarang belum dievaluasi ulang.
- Set uji, set kalibrasi, dan isi Mode Panduan masih berupa draf yang disusun dengan bantuan AI dan belum ditinjau manusia (`eval/DRAF_REVIEW.md`).
- Rincian lain ada di bagian keterbatasan `docs/LAPORAN_PEMBANGUNAN.md`.
