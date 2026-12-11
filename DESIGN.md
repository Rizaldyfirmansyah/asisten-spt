# DESIGN.md — Asisten SPT Coretax

Arah visual frontend. Bagian "Dari pemilik proyek" dicatat dari jawaban pemilik, tidak ditambah agen.
Teks antarmuka baku tetap dari `docs/PRD.md` §7.3 (aturan proyek nomor 7) dan tidak diubah.

## Dari pemilik proyek
- **Mood:** tenang dan menenangkan.
- **Palet:** hangat (krem/cokelat muda) dengan satu aksen oranye.
- **Tipografi:** serif untuk judul, sans-serif untuk isi.
- **Dial:** ENERGY 2 / RHYTHM 1 / MOTION 2

## Keputusan implementasi agen (satu baris alasan per keputusan, antislop R-31)
- **Design Read:** layanan tanya jawab dan panduan langkah demi langkah untuk pelapor SPT perdana, gaya kertas hangat dengan judul serif, dial ENERGY 2 / RHYTHM 1 / MOTION 2.
- **Warna inti (2 netral + 1 aksen):** kertas `#FBF6EC`, permukaan `#FFFDF8`, tinta `#2B2118`, teks pendukung `#6B5B4B`, aksen oranye `#B4440A`, tint aksen `#F6E3D3`, garis input `#857359`, garis hias `#D9C9AE`. Alasan: krem/cokelat/oranye sesuai arah pemilik; semua teks lolos WCAG AA (terendah: teks pendukung 6,05:1, aksen di atas kertas 5,17:1). Teks aksen tidak ditaruh di atas tint (4,47:1), tint hanya untuk teks tinta.
- **Aksen oranye hanya untuk:** tombol utama, angka langkah, fokus, dan tautan. Alasan: satu aksen di momen penting, bukan di semua tempat.
- **Huruf:** judul `Georgia`/serif sistem, isi `system-ui`. Alasan: tanpa permintaan ke layanan font pihak ketiga (privasi, NF-03) dan serif/sans sesuai arah pemilik.
- **Motif identitas:** angka langkah serif oranye pada daftar bernomor jawaban dan pada panduan. Alasan: isi produk ini adalah prosedur bernomor.
- **Radius:** 6 px untuk kontrol, 10 px untuk kartu dan balon pesan, tidak ada bentuk pil. Alasan: hierarki ringan tanpa kesan permainan.
- **Bayangan:** tidak dipakai. Alasan: kedalaman cukup dari garis dan tint; tenang.
- **Gerak (MOTION 2):** transisi 150 ms pada hover/fokus dan kemunculan pesan baru; berhenti di bawah `prefers-reduced-motion`. Indikator "Asisten sedang menulis…" berupa teks statis (tanpa animasi tak berujung).
- **Tema:** terang saja, tanpa tombol gelap/terang. Alasan: identitas merek adalah kertas krem hangat; tema gelap belum diminta pemilik.
- **Logo:** belum ada. Pakai nama "Asisten SPT Coretax" sebagai teks serif (R-23). Tidak ada ikon aplikasi.
- **Ikon:** hanya yang diminta SRS §10.2: 👍/👎 (umpan balik), ⚠ (status warning), ✓ (langkah terlewati). Tanpa pustaka ikon.
- **Fokus per layar:** Tanya Jawab = kolom pertanyaan dan jawaban terbaru; Panduan = isi langkah aktif.

## Batasan dari spesifikasi (bukan pilihan visual)
- Responsif mulai 360 px, target sentuh minimal 44 px, kontras WCAG AA (SRS §10.3).
- Penafian selalu tampil di semua rute dan tidak bisa ditutup (SRS §10.2).
