#!/usr/bin/env python3
"""WarungDesk — unit test (stdlib unittest)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "src"))

from agent import draft_reply, retrieve_kb, triage  # noqa: E402


class TestTriage(unittest.TestCase):
    def test_golden_triage(self):
        golden = json.loads((ROOT / "data" / "golden.json").read_text())
        self.assertEqual(len(golden), 20)
        wrong = []
        for g in golden:
            r = triage(g["text"])
            if r["category"] != g["category"] or r["priority"] != g["priority"]:
                wrong.append((g["id"], g["category"], r["category"],
                              g["priority"], r["priority"]))
        self.assertEqual(wrong, [], "golden salah triase: %s" % wrong)

    def test_triage_shape(self):
        r = triage("printer struk tidak keluar")
        self.assertIn(r["category"],
                      ["tagihan", "bug_kasir", "stok", "pengiriman", "akun", "fitur"])
        self.assertIn(r["priority"], ["urgent", "tinggi", "normal", "rendah"])
        self.assertIn(r["sentiment"], ["negatif", "netral", "positif"])
        self.assertGreaterEqual(r["confidence"], 0.0)
        self.assertLessEqual(r["confidence"], 1.0)

    def test_urgent_rule(self):
        r = triage("tolong segera, saya tidak bisa jualan hari ini")
        self.assertEqual(r["priority"], "urgent")


class TestDraft(unittest.TestCase):
    def test_draft_contains_slots_and_citations(self):
        d = draft_reply({"id": "T-TEST",
                         "text": "Bu Sari, pesanan ORD-4521 sudah 3 hari belum sampai"})
        self.assertIn("Bu Sari", d["draft"])
        self.assertIn("ORD-4521", d["draft"])
        self.assertEqual(len(d["citations"]), 3)
        for c in d["citations"]:
            self.assertIn("id", c)
            self.assertIn("title", c)
        self.assertIn("DRAF", d["draft"])
        self.assertIn("menunggu persetujuan", d["draft"])

    def test_kb_retrieval_relevant(self):
        cites = retrieve_kb("printer struk tidak keluar", category="bug_kasir")
        self.assertEqual(len(cites), 3)
        self.assertTrue(any("Printer" in c["title"] for c in cites),
                        "sitasi printer tidak ketemu: %s" % cites)

    def test_draft_for_each_category(self):
        samples = {
            "tagihan": "tagihan saya double sudah bayar Rp 50.000",
            "bug_kasir": "saldo kasir tidak cocok setelah tutup toko",
            "stok": "stok gula habis tapi di aplikasi masih 10",
            "pengiriman": "pesanan ORD-1234 belum sampai",
            "akun": "saya lupa password akun",
            "fitur": "tolong tambahkan laporan penjualan PDF",
        }
        for cat, text in samples.items():
            d = draft_reply({"text": text})
            self.assertEqual(d["triage"]["category"], cat, text)
            self.assertTrue(len(d["draft"]) > 50)


class TestNoAutoSend(unittest.TestCase):
    def test_no_send_function(self):
        src = (ROOT / "src" / "agent.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"def\s+send\w*\s*\(", src),
                          "agent.py tidak boleh punya fungsi kirim otomatis")
        self.assertNotIn("smtplib", src)
        self.assertNotIn("requests.post", src)

    def test_browser_model_loads(self):
        bm = json.loads((ROOT / "model" / "browser_model.json").read_text())
        self.assertIn("vocab", bm)
        self.assertIn("idf", bm)
        self.assertIn("heads", bm)
        self.assertEqual(set(bm["heads"]),
                         {"category", "priority", "sentiment"})
        self.assertLess((ROOT / "model" / "browser_model.json").stat().st_size,
                        1024 * 1024, "browser model harus < 1 MB")


if __name__ == "__main__":
    unittest.main()
