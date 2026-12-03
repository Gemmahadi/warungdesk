#!/usr/bin/env python3
"""WarungDesk — agen triase + draf balasan tiket (server-side, Python).

triage(text) -> kategori / prioritas / sentimen / confidence.
draft_reply(ticket) -> draf Bahasa Indonesia + sitasi KB (top-3, TF-IDF cosine).
Antrean persetujuan: outbox.jsonl (status draft / approved / rejected).
TIDAK ADA jalur kirim otomatis: modul ini tidak punya fungsi kirim apa pun.
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "model" / "model.joblib"
KB_PATH = ROOT / "data" / "kb.json"
OUTBOX_PATH = ROOT / "outbox.jsonl"

_model = None
_kb = None
_kb_vec = None
_kb_mat = None


def _load():
    global _model, _kb, _kb_vec, _kb_mat
    if _model is None:
        _model = joblib.load(MODEL_PATH)
    if _kb is None:
        _kb = json.loads(KB_PATH.read_text(encoding="utf-8"))
        _kb_vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        _kb_mat = _kb_vec.fit_transform(
            [a["title"] + " " + a["body"] for a in _kb])
    return _model


def _predict(head_name, X):
    clf = _model["heads"][head_name]
    proba = clf.predict_proba(X)[0]
    i = int(proba.argmax())
    return str(clf.classes_[i]), float(proba[i])


def triage(text):
    """Triase satu teks tiket. Mengembalikan dict hasil."""
    _load()
    vec = _model["vectorizer"]
    X = vec.transform([text])
    category, conf = _predict("category", X)
    priority, _ = _predict("priority", X)
    sentiment, _ = _predict("sentiment", X)
    low = text.lower()
    if any(m in low for m in _model["urgent_markers"]):
        priority = "urgent"
    return {"category": category, "priority": priority,
            "sentiment": sentiment, "confidence": round(conf, 4)}


def retrieve_kb(text, category=None, top_n=3):
    """Retrieval KB: TF-IDF cosine, utamakan artikel kategori yang sama."""
    _load()
    q = _kb_vec.transform([text])
    sims = cosine_similarity(q, _kb_mat)[0]
    order = sorted(range(len(_kb)), key=lambda i: -sims[i])
    if category:
        order = sorted(order, key=lambda i: (0 if _kb[i]["category"] == category else 1, -sims[i]))
    return [{"id": _kb[i]["id"], "title": _kb[i]["title"],
             "category": _kb[i]["category"], "score": round(float(sims[i]), 4)}
            for i in order[:top_n]]


def extract_slots(text):
    """Slot untuk draf: nama, nomor pesanan, nominal (regex, tanpa data pribadi)."""
    m = re.search(r"\b(Bu|Pak|Mbak|Mas)\s+[A-Z][a-z]+", text)
    name = m.group(0) if m else "Bapak/Ibu"
    m = re.search(r"ORD-\d{4}", text)
    order = m.group(0) if m else None
    m = re.search(r"Rp\s?[\d.]+", text)
    nominal = m.group(0) if m else None
    return {"name": name, "order": order, "nominal": nominal}


TEMPLATES = {
    "tagihan": ("Terima kasih sudah menghubungi KasirKu, {name}. "
                "Kami sudah memeriksa tagihan Anda{order_phrase}{nominal_phrase}. "
                "Rincian tagihan dapat dicek di menu Langganan > Tagihan. "
                "Jika ada biaya yang tidak sesuai, tim kami akan membantu mencocokkannya."),
    "bug_kasir": ("Mohon maaf atas kendala di kasir, {name}. "
                  "Kami memahami ini mengganggu operasional toko Anda{order_phrase} — "
                  "selisih{nominal_phrase} perlu segera dicocokkan. "
                  "Silakan coba langkah pada panduan di bawah ini, dan jika masih bermasalah "
                  "kirimkan tangkapan layar error agar tim teknis kami bisa membantu lebih lanjut."),
    "stok": ("Terima kasih atas laporannya, {name}. "
             "Selisih stok biasanya dapat diperbaiki dengan stok opname{nominal_phrase}. "
             "Silakan ikuti panduan di bawah ini untuk mencocokkan stok di aplikasi dengan stok fisik di gudang."),
    "pengiriman": ("Mohon maaf atas keterlambatan pengiriman{order_phrase}, {name}. "
                   "Kami sedang memeriksa status paket Anda ke kurir. "
                   "Silakan lacak pesanan dengan nomor resi di menu Pesanan > Detail."),
    "akun": ("Mohon maaf atas kendala akses akun, {name}. "
             "Demi keamanan, jangan bagikan password atau kode OTP ke siapa pun. "
             "Silakan ikuti panduan di bawah ini untuk memulihkan akses akun Anda."),
    "fitur": ("Terima kasih atas usulannya, {name}! "
              "Masukan seperti ini membantu kami memprioritaskan pengembangan KasirKu. "
              "Usulan Anda sudah kami catat dan akan dipertimbangkan untuk pembaruan berikutnya."),
}


def draft_reply(ticket):
    """Buat draf balasan + sitasi KB. ticket: dict dengan kunci 'text' (dan 'id' opsional)."""
    text = ticket["text"]
    result = triage(text)
    citations = retrieve_kb(text, category=result["category"], top_n=3)
    slots = extract_slots(text)
    order_phrase = (" untuk pesanan %s" % slots["order"]) if slots["order"] else ""
    nominal_phrase = (" sebesar %s" % slots["nominal"]) if slots["nominal"] else ""
    body = TEMPLATES[result["category"]].format(
        name=slots["name"], order_phrase=order_phrase,
        nominal_phrase=nominal_phrase)
    steps = "\n".join("- %s" % c["title"] for c in citations)
    draft = ("%s\n\nPanduan terkait:\n%s\n\n"
             "Balasan ini masih DRAF dan menunggu persetujuan Anda sebelum dikirim."
             % (body, steps))
    return {"ticket_id": ticket.get("id"), "triage": result,
            "citations": citations, "slots": slots, "draft": draft}


def queue_draft(ticket, draft_result):
    """Simpan draf ke antrean persetujuan (outbox.jsonl, status 'draft')."""
    entry = {"ticket_id": ticket.get("id"), "text": ticket["text"],
             "triage": draft_result["triage"],
             "citations": draft_result["citations"],
             "draft": draft_result["draft"], "status": "draft"}
    with open(OUTBOX_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def set_outbox_status(ticket_id, status):
    """Ubah status draf di antrean: 'approved' atau 'rejected'."""
    assert status in ("approved", "rejected"), "status harus approved/rejected"
    lines = []
    changed = False
    if OUTBOX_PATH.exists():
        for line in OUTBOX_PATH.read_text(encoding="utf-8").splitlines():
            e = json.loads(line)
            if e.get("ticket_id") == ticket_id and e.get("status") == "draft":
                e["status"] = status
                changed = True
            lines.append(e)
    with open(OUTBOX_PATH, "w", encoding="utf-8") as f:
        for e in lines:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return changed
