# WarungDesk — Hasil Evaluasi

Model: TF-IDF (word 1–2 gram) + LogisticRegression, tiga kepala (kategori / prioritas / sentimen).
Split: stratified 1000 latih / 200 uji, seed 42. Tanggal run: lihat git log / waktu file ini ditulis.

## Ringkasan

| Metrik | Nilai |
|---|---|
| Akurasi kategori (held-out 200) | 1.0000 |
| F1 makro kategori | 1.0000 |
| F1 terendah (kelas) | 1.0000 (akun) |
| Akurasi prioritas (classifier + aturan darurat) | 1.0000 |
| Akurasi sentimen | 0.9350 |
| Akurasi kategori pada tiket ber-noise (20% kata dihapus) | 1.0000 |
| Akurasi golden set — kategori (20 tiket) | 1.0000 |
| Akurasi golden set — prioritas (20 tiket) | 1.0000 |
| Akurasi model browser (browser_model.json, held-out 200) | 1.0000 |
| Kesepakatan server vs browser | 1.0000 |
| Latensi rata-rata triase | 6.43 ms |
| Sitasi KB relevan (top-3, 50 tiket) | 1.00 |
| Ukuran browser_model.json | 128.1 KB |

## Precision / Recall / F1 per kategori

| Kategori | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| akun | 1.0000 | 1.0000 | 1.0000 | 33 |
| bug_kasir | 1.0000 | 1.0000 | 1.0000 | 38 |
| fitur | 1.0000 | 1.0000 | 1.0000 | 30 |
| pengiriman | 1.0000 | 1.0000 | 1.0000 | 29 |
| stok | 1.0000 | 1.0000 | 1.0000 | 37 |
| tagihan | 1.0000 | 1.0000 | 1.0000 | 33 |

## Confusion Matrix (baris = benar, kolom = prediksi)

Kelas berurutan: akun, bug_kasir, fitur, pengiriman, stok, tagihan

|  | akun | bug_kasir | fitur | pengiriman | stok | tagihan |
|---|---|---|---|---|---|---|
| akun | 33 | 0 | 0 | 0 | 0 | 0 |
| bug_kasir | 0 | 38 | 0 | 0 | 0 | 0 |
| fitur | 0 | 0 | 30 | 0 | 0 | 0 |
| pengiriman | 0 | 0 | 0 | 29 | 0 | 0 |
| stok | 0 | 0 | 0 | 0 | 37 | 0 |
| tagihan | 0 | 0 | 0 | 0 | 0 | 33 |

## Catatan
- Held-out set berasal dari distribusi template yang sama dengan data latih, jadi akurasi 1.0000 mengukur konsistensi pada distribusi tersebut — BUKAN generalisasi ke bahasa bebas. Uji generalisasi yang lebih keras: golden set tulis tangan (20/20) dan tiket ber-noise 20%% kata dihapus (lihat tabel).
- Angka noise menunjukkan model tetap bekerja saat pelanggan menulis singkat / ada kata hilang, kondisi umum di chat WhatsApp.
- Prioritas 'urgent' ditegakkan juga oleh aturan kata darurat (segera, mendesak, darurat, tidak bisa jualan, dst).
- Model browser adalah model yang sama (koefisien terkuantisasi 4 desimal); perbedaan akurasi vs server murni efek kuantisasi.
- Semua angka di atas dihitung oleh `src/evaluate.py` dari held-out set yang sama dengan `src/train.py`.
