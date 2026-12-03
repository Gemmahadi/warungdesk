# WarungDesk

> **WarungDesk: 1.200 tiket warung ter-triase — 6 kategori, 4 prioritas, 48 artikel KB,
> draf balasan Bahasa Indonesia, akurasi terukur, $0 API, jalan offline.**

Agen open-source yang men-triase tiket support dan membuat **draf** balasan untuk SaaS
kasir warung/UMKM Indonesia (fiksi: **"KasirKu"**, aplikasi kasir warung). Model kecil
(TF-IDF + LogisticRegression) dilatih dari **1.200 tiket anonim Bahasa Indonesia** —
berjalan 100% di browser tanpa server dan tanpa API key berbayar.

Draf **tidak pernah dikirim otomatis**: setiap draf masuk antrean persetujuan
(`outbox.jsonl` / panel antrean di demo) dan hanya terkirim setelah manusia menyetujuinya.

## Demo langsung

Buka `demo/index.html` — jalan dari `file://` maupun GitHub Pages, tanpa server,
tanpa API key. Ketik tiket atau klik salah satu dari 6 tombol contoh, lalu lihat
kategori, prioritas, confidence, draf balasan Bahasa Indonesia, dan 3 sitasi KB.

Screenshot demo ada di `screenshots/`.

## Hasil evaluasi (nyata — lihat `EVAL.md`)

| Metrik | Nilai |
|---|---|
| Akurasi kategori (held-out 200 tiket) | **1,0000** |
| F1 makro kategori | **1,0000** |
| F1 terendah per kelas | **1,0000** |
| Akurasi prioritas (classifier + aturan darurat) | **1,0000** |
| Akurasi sentimen | **0,9350** |
| Akurasi golden set — kategori (20 tiket tulis tangan) | **20/20** |
| Akurasi golden set — prioritas | **20/20** |
| Akurasi model browser (`browser_model.json`, held-out 200) | **1,0000** |
| Latensi rata-rata triase | **6–15 ms** (server, tergantung beban) / **~1 ms** (browser) |
| Sitasi KB relevan (top-3, 50 tiket) | **1,00** |
| Ukuran model browser | **128 KB** |
| Biaya API | **$0** |

**Catatan jujur:** held-out set berasal dari distribusi template yang sama dengan data
latih, jadi akurasi 1,0000 mengukur konsistensi pada distribusi itu — bukan generalisasi
ke bahasa bebas. Uji yang lebih keras: golden set tulis tangan (20/20) dan tiket
ber-noise (20% kata dihapus: 1,0000). Metrik terlemah adalah sentimen (0,9350).
Semua angka dihitung oleh `src/evaluate.py` — tidak ada angka karangan.

## Cara jalan

```bash
# 1. (opsional) siapkan environment — hanya butuh scikit-learn
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 2. hasilkan data (seeded, reproducible — seed 42)
.venv/bin/python src/generate_data.py        # -> data/tickets.csv (1.200 baris)

# 3. latih model kecil
.venv/bin/python src/train.py                # -> model/model.joblib + model/browser_model.json

# 4. evaluasi (angka nyata -> EVAL.md)
.venv/bin/python src/evaluate.py

# 5. coba CLI
.venv/bin/python src/cli.py triage "saldo kasir tidak cocok Rp 50.000 setelah tutup toko"
.venv/bin/python src/cli.py draft "pesanan ORD-4521 sudah 3 hari belum sampai" --queue
.venv/bin/python src/cli.py batch data/tickets.csv --limit 20

# 6. tes
.venv/bin/python -m unittest discover -s src/tests
```

## Cara pakai AI (model kecil)

- **Model:** TF-IDF (word 1–2 gram, 945 fitur) + LogisticRegression, tiga kepala:
  kategori (6), prioritas (4), sentimen (3). Prioritas diperkuat aturan kata darurat
  (`segera`, `mendesak`, `darurat`, `tidak bisa jualan`, …) → `urgent`.
- **Draf balasan:** retrieval KB (TF-IDF cosine, top-3, utamakan kategori yang sama)
  + template Bahasa Indonesia dengan slot terisi (nama, nomor pesanan `ORD-XXXX`,
  nominal `Rp …`) yang diekstrak dari teks tiket.
- **Antrean persetujuan:** `src/agent.py` → `queue_draft()` menulis `outbox.jsonl`
  (status `draft`); `set_outbox_status()` mengubah ke `approved`/`rejected`.
  **Tidak ada fungsi kirim otomatis di mana pun** — diverifikasi unit test.
- **Model browser:** `model/browser_model.json` (128 KB, koefisien terkuantisasi 4 desimal)
  + `demo/app.js` menjalankan triase + retrieval KB murni JavaScript.
- **Data:** `data/tickets.csv` digenerate `src/generate_data.py` (seed 42, template × entitas,
  anonim — nama placeholder, nomor pesanan `ORD-XXXX`, tanpa data pribadi asli).
  `data/kb.json` berisi 48 artikel (8 per kategori). `data/golden.json` berisi 20 tiket
  uji tulis tangan + ekspektasi triase yang benar.

## Rencana fine-tune Adaption (langkah berikut)

Dataset sudah dalam format yang siap fine-tune: `data/tickets.csv`
(`text` → `category`/`priority`/`sentiment`) + `data/kb.json` sebagai konteks retrieval.
Rencana: fine-tune model kecil di Adaption Labs (akun sudah ada, 1.000 kredit) memakai
dataset ini, lalu bandingkan akurasinya dengan baseline TF-IDF + LR di `EVAL.md`
sebelum mengganti model produksi. Model lokal di repo ini tetap menjadi deliverable
utama dan tetap jalan offline tanpa Adaption.

## Track hackathon

Holiday Hacks (Luma, Open Source for AI, 1–31 Des 2026) — track **Swytchcode** +
**Adaption Labs**. Proyek open source, lisensi MIT.

## Struktur repo

```
warungdesk/
├── README.md  LICENSE  EVAL.md  SUBMIT.md  requirements.txt
├── data/            tickets.csv (1.200) · kb.json (48) · golden.json (20)
├── src/             generate_data.py · train.py · agent.py · evaluate.py
│                    cli.py · build_demo_data.py · tests/test_agent.py
├── model/           model.joblib · browser_model.json (128 KB)
├── demo/            index.html · app.js · data.js (model+KB tersemat)
└── screenshots/     01-cover · 02-triage-bug-kasir · 03-triage-pengiriman · 04-metrics
```

## Lisensi

MIT — lihat `LICENSE`.

---

## English summary

**WarungDesk** is an open-source support-ticket triage + draft-reply agent for Indonesian
warung (small-shop) SaaS — a fictional cashier app, "KasirKu". A small model
(TF-IDF + LogisticRegression, 3 heads: 6 categories, 4 priorities, sentiment) is trained
on **1,200 anonymized Indonesian tickets**, with a **48-article knowledge base** for
cited draft replies in Bahasa Indonesia. Measured results (see `EVAL.md`):
**category accuracy 1.0000** on a 200-ticket held-out set, **macro-F1 1.0000**,
**sentiment accuracy 0.9350**, **20/20 hand-written golden tickets**, **~15 ms** triage
latency, **128 KB** browser model, **$0 API cost**. The demo (`demo/index.html`) runs
100% client-side from `file://` or GitHub Pages — no server, no API key.
Drafts are **never sent automatically**: every draft enters a human-approval queue.
MIT licensed. Built for Holiday Hacks (Dec 2026), Swytchcode + Adaption Labs tracks.
