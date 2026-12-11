"""Fixed UI strings from PRD §7.3 (backend side). Do not reword."""
NOT_FOUND = ("Maaf, informasi tersebut tidak ditemukan pada dokumen resmi yang menjadi sumber asisten ini. "
             "Silakan hubungi kanal resmi DJP: Kring Pajak 1500200, *live chat* di pajak.go.id, atau kantor pajak terdekat.")
CITATION_WARNING = ("Catatan: sebagian isi jawaban ini tidak dapat dipastikan sumbernya. "
                    "Periksa kembali pada dokumen resmi yang tercantum.")
SERVICE_ERROR = "Layanan sedang tidak dapat menjawab. Silakan coba beberapa saat lagi."
RATE_LIMITED = "Terlalu banyak pertanyaan dalam waktu singkat. Tunggu sebentar lalu coba lagi."
EMPTY_QUESTION = "Pertanyaan tidak boleh kosong."
LONG_QUESTION = "Pertanyaan maksimal 1.000 karakter."

# Small talk (greeting/thanks only): answered without retrieval or LLM.
GREETING = ("Halo! Saya Asisten SPT Coretax. Saya bisa membantu menjelaskan cara melaporkan SPT Tahunan orang pribadi "
            "di Coretax, misalnya aktivasi akun, kode otorisasi, membuat konsep SPT, mengisi lampiran, membayar kurang bayar, "
            "atau membetulkan SPT. Apa yang ingin Anda tanyakan?")
THANKS = "Sama-sama! Kalau ada hal lain soal pelaporan SPT Tahunan di Coretax, silakan tanyakan."
