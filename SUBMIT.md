# WarungDesk — Paket Submit (Holiday Hacks)

## Judul proyek

**WarungDesk: 1.200 tiket warung ter-triase — 6 kategori, 4 prioritas, 48 artikel KB,
draf balasan Bahasa Indonesia, akurasi terukur, $0 API, jalan offline.**

## Pitch (2 kalimat)

WarungDesk adalah agen open-source yang men-triase tiket support dan membuat draf
balasan Bahasa Indonesia untuk SaaS kasir warung/UMKM — model kecil (TF-IDF +
LogisticRegression) yang benar-benar dilatih dari 1.200 tiket anonim, berjalan 100%
di browser tanpa server atau API key berbayar, dengan antrean persetujuan manusia
sehingga draf tidak pernah terkirim otomatis. Hasil terukur: akurasi kategori 1,0000
(held-out 200 tiket), F1 makro 1,0000, golden set tulis tangan 20/20, sentimen 0,9350,
latensi ~15 ms, model browser 128 KB.

## Link

- Repo: https://github.com/Gemmahadi/warungdesk
- Demo: https://gemmahadi.github.io/warungdesk/
- Lisensi: MIT

## Track

Swytchcode + Adaption Labs (Holiday Hacks, Luma — Open Source for AI, 1–31 Des 2026).

## Cara pakai AI

Model kecil lokal: TF-IDF (word 1–2 gram) + LogisticRegression, tiga kepala (kategori /
prioritas / sentimen), dilatih dari 1.200 tiket anonim Bahasa Indonesia
(`src/train.py`, split 1000/200, seed 42). Draf balasan memakai retrieval KB
(TF-IDF cosine, top-3 dari 48 artikel) + template Bahasa Indonesia dengan slot
terisi (nama, nomor pesanan, nominal). Model yang sama diekspor terkuantisasi
(`model/browser_model.json`, 128 KB) dan berjalan murni JavaScript di demo.
Rencana berikut: fine-tune di Adaption Labs memakai dataset yang sama
(`data/tickets.csv` sudah dalam format siap fine-tune); model lokal tetap
deliverable utama dan tetap jalan offline.

## Cara coba (2 menit)

1. Buka demo: https://gemmahadi.github.io/warungdesk/ (atau `demo/index.html` dari `file://`).
2. Klik tombol contoh “Bug kasir” → triase (Bug Kasir / Tinggi / 97,7%) + draf + 3 sitasi KB tampil.
3. Atau lokal: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt &&
   .venv/bin/python src/train.py && .venv/bin/python src/evaluate.py`
   lalu `python3 src/cli.py triage "saldo kasir tidak cocok Rp 50.000 setelah tutup toko"`.

## Bukti terukur

- `EVAL.md` — akurasi, F1 per kelas, confusion matrix, latensi, paritas model browser.
- `screenshots/` — cover, hasil triase bug_kasir, hasil triase pengiriman, panel metrik.
- `src/tests/test_agent.py` — 8 unit test (golden triase, draf + slot + sitasi,
  tanpa fungsi kirim otomatis, browser model < 1 MB) — semua PASS.
