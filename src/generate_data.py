#!/usr/bin/env python3
"""WarungDesk — generator dataset tiket anonim (seeded, reproducible).

Menghasilkan data/tickets.csv: 1.200 tiket Bahasa Indonesia untuk SaaS kasir
warung fiktif "KasirKu". Template x entitas, seed 42 -> file identik tiap run.
Anonim: nama placeholder ("Bu Sari", "Pak Budi"), nomor pesanan "ORD-XXXX".
"""
import csv
import random
import sys
from pathlib import Path

SEED = 42
N_TICKETS = 1200

NAMES = ["Bu Sari", "Pak Budi", "Mbak Rina", "Mas Joko", "Bu Dewi", "Pak Agus",
         "Mbak Tini", "Pak Slamet", "Bu Yuni", "Mas Andi", "Bu Ratna", "Pak Dedi"]
ITEMS = ["gula", "beras", "minyak goreng", "kopi", "teh", "mie instan",
         "telur", "tepung terigu", "susu", "sabun", "rokok", "air mineral",
         "kecap", "garam", "santan", "biskuit"]
NOMINALS = ["Rp 10.000", "Rp 25.000", "Rp 50.000", "Rp 75.000", "Rp 100.000",
            "Rp 150.000", "Rp 200.000", "Rp 500.000"]
CHANNELS = ["whatsapp", "email", "aplikasi", "telepon"]

# (kategori, prioritas_default, sentimen_default, [template ...])
# {name} {item} {nominal} {order} {n} diisi dari entitas.
TEMPLATES = {
    "tagihan": ("normal", "negatif", [
        "saya {name}, tagihan langganan bulan ini kok naik jadi {nominal} padahal paket saya yang lama",
        "kenapa tagihan saya double, sudah bayar {nominal} tapi masih ditagih lagi",
        "mohon periksa invoice {order}, totalnya {nominal} tidak sesuai pemakaian saya",
        "saya sudah transfer {nominal} untuk langganan tapi status masih belum aktif",
        "tagihan {order} kok ada biaya tambahan {nominal} yang tidak saya kenali",
        "minta rincian tagihan bulan ini, total {nominal} terasa lebih besar dari biasanya",
        "saya {name}, pembayaran {nominal} sudah berhasil tapi akun masih terkunci",
        "tolong cek, saya bayar {nominal} lewat transfer tapi belum masuk",
        "kenapa langganan saya diperpanjang otomatis, saya tidak setuju dengan biaya {nominal}",
        "invoice {order} nominalnya {nominal}, padahal promo bulan lalu katanya gratis",
    ]),
    "bug_kasir": ("tinggi", "negatif", [
        "printer struk tidak keluar setelah transaksi, padahal sudah cetak ulang {n} kali",
        "saldo kasir tidak cocok {nominal} setelah tutup toko semalam",
        "aplikasi kasir tiba-tiba keluar sendiri saat ada pelanggan, transaksi hilang",
        "barcode tidak bisa di-scan, harus ketik manual semua barang",
        "kasir error saat hitung kembalian, pelanggan komplain",
        "layar kasir nge-freeze waktu buka tutup shift, tidak bisa lanjut",
        "struk yang keluar terpotong, hanya setengah saja",
        "aplikasi tidak bisa dibuka pagi ini, muncul tulisan error terus",
        "harga barang di kasir beda dengan harga di rak, pelanggan protes",
        "transaksi gagal tersimpan, padahal uang sudah diterima dari pelanggan",
    ]),
    "stok": ("normal", "netral", [
        "stok {item} habis tapi di aplikasi masih {n}, jadi saya jual ke pelanggan ternyata kosong",
        "stok {item} di aplikasi tidak berkurang setelah penjualan kemarin",
        "saya mau tambah stok {item} sebanyak {n} tapi tidak bisa disimpan",
        "stok opname {item} selisih {n} dengan catatan aplikasi",
        "barang {item} masuk {n} tapi tidak muncul di daftar stok",
        "mohon bantu, stok {item} saya minus, padahal tidak pernah jual sebanyak itu",
        "stok {item} sudah habis, kapan ada pengingat stok menipis",
        "saya salah input stok {item}, bagaimana cara memperbaikinya",
        "stok {item} tercatat {n} padahal gudang sudah kosong sejak kemarin",
        "laporan stok {item} tidak sesuai dengan yang saya hitung manual",
    ]),
    "pengiriman": ("normal", "negatif", [
        "pesanan {order} sudah {n} hari belum sampai, pelanggan sudah menunggu",
        "kurir belum mengambil pesanan {order} dari kemarin",
        "pesanan {order} statusnya sudah terkirim tapi barang belum diterima",
        "mohon cek resi pesanan {order}, tidak bisa dilacak",
        "pesanan {order} salah alamat, tolong diubah sebelum dikirim",
        "barang pesanan {order} datang rusak, bagaimana cara komplain",
        "pengiriman {order} terlambat {n} hari, pelanggan minta refund",
        "saya mau batalkan pesanan {order} karena pengiriman terlalu lama",
        "pesanan {order} sudah dibayar {nominal} tapi belum diproses",
        "kurir bilang alamat tidak ditemukan padahal alamat sudah benar",
    ]),
    "akun": ("tinggi", "negatif", [
        "saya lupa password akun, email reset tidak masuk-masuk",
        "akun saya tidak bisa login padahal password sudah benar",
        "tolong ganti nomor HP akun saya, nomor lama sudah tidak aktif",
        "akun saya terkunci setelah salah password {n} kali",
        "saya {name}, mau ganti email akun ke yang baru",
        "akun cabang saya tidak bisa akses laporan penjualan",
        "tolong hapus akun toko lama saya, sudah tidak dipakai",
        "verifikasi akun saya gagal terus, KTP sudah di-upload",
        "akun saya dipakai orang lain, ada transaksi yang bukan saya",
        "saya tidak bisa tambah karyawan ke akun toko saya",
    ]),
    "fitur": ("rendah", "netral", [
        "bisakah ditambahkan laporan penjualan harian dalam bentuk PDF",
        "saya usul ada pengingat otomatis kalau stok {item} menipis",
        "tolong tambahkan fitur diskon khusus pelanggan langganan",
        "apakah bisa kasir dipakai offline saat internet mati",
        "saya mau fitur cetak label harga untuk barang {item}",
        "bisakah ada mode gelap untuk aplikasi kasir malam hari",
        "usulan: tombol cepat untuk barang {item} yang sering terjual",
        "apakah ada rencana fitur loyalty poin untuk pelanggan",
        "saya mau ekspor laporan ke Excel, apakah sudah bisa",
        "tolong tambahkan notifikasi WhatsApp saat ada pesanan masuk",
    ]),
}

# Kata darurat -> prioritas urgent (aturan prioritas)
URGENT_MARKERS = ["segera", "mendesak", "darurat", "tidak bisa jualan",
                   "toko tutup", "rugi besar", "pelanggan marah besar",
                   "uang hilang", "akun dipakai orang lain", "sekarang juga"]
URGENT_SUFFIX = [
    " tolong segera, saya tidak bisa jualan hari ini",
    " ini mendesak, toko saya tidak bisa beroperasi",
    " mohon segera ditangani, pelanggan sudah marah besar",
    " darurat, saya rugi besar kalau tidak cepat selesai",
]


def build_row(rng, i):
    cat = rng.choice(list(TEMPLATES))
    prio, sent, templates = TEMPLATES[cat]
    text = rng.choice(templates).format(
        name=rng.choice(NAMES), item=rng.choice(ITEMS),
        nominal=rng.choice(NOMINALS),
        order="ORD-%04d" % rng.randint(1000, 9999),
        n=rng.randint(2, 20))
    # ~12% tiket mendapat penanda darurat -> urgent
    if rng.random() < 0.12:
        text += rng.choice(URGENT_SUFFIX)
        prio = "urgent"
    # sedikit variasi sentimen pada tiket netral
    if sent == "netral" and rng.random() < 0.25:
        sent = "positif"
    channel = rng.choice(CHANNELS)
    return {"id": "TKT-%04d" % (i + 1), "text": text, "category": cat,
            "priority": prio, "sentiment": sent, "channel": channel}


def main():
    out = Path(__file__).resolve().parent.parent / "data" / "tickets.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    rows = [build_row(rng, i) for i in range(N_TICKETS)]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "text", "category", "priority",
                                          "sentiment", "channel"])
        w.writeheader()
        w.writerows(rows)
    print("wrote %s (%d rows)" % (out, len(rows)))


if __name__ == "__main__":
    main()
