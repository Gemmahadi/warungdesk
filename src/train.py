#!/usr/bin/env python3
"""WarungDesk — latih model kecil triase tiket (TF-IDF + LogisticRegression).

Split stratified 1000 latih / 200 uji (seed 42). Satu vectorizer TF-IDF
(word 1-2 gram) bersama, tiga kepala: kategori (6), prioritas (4), sentimen (3).
Prioritas akhir: classifier + aturan kata darurat -> urgent.
Menyimpan model/model.joblib dan model/browser_model.json (terkuantisasi, <1 MB).
"""
import csv
import json
import random
import time
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "tickets.csv"
MODEL_DIR = ROOT / "model"

CATEGORIES = ["akun", "bug_kasir", "fitur", "pengiriman", "stok", "tagihan"]
PRIORITIES = ["normal", "rendah", "tinggi", "urgent"]
SENTIMENTS = ["negatif", "netral", "positif"]

URGENT_MARKERS = ["segera", "mendesak", "darurat", "tidak bisa jualan",
                  "toko tutup", "rugi besar", "pelanggan marah besar",
                  "uang hilang", "akun dipakai orang lain", "sekarang juga"]


def apply_urgent_rule(texts, preds):
    out = []
    for t, p in zip(texts, preds):
        low = t.lower()
        if any(m in low for m in URGENT_MARKERS):
            out.append("urgent")
        else:
            out.append(p)
    return out


def train_head(vec, X, y, classes):
    clf = LogisticRegression(max_iter=1000, C=10.0, multi_class="auto")
    clf.fit(X, y)
    return clf


def stratified_split(rows, test_size=200, seed=42):
    """Split stratified per kategori (tanpa pandas)."""
    rng = random.Random(seed)
    by_cat = {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append(r)
    test, train = [], []
    # hitung jatah uji per kategori agar totalnya persis test_size
    quotas = {cat: int(len(rs) * test_size / len(rows))
              for cat, rs in by_cat.items()}
    remainder = test_size - sum(quotas.values())
    for cat in sorted(by_cat, key=lambda c: -len(by_cat[c])):
        if remainder <= 0:
            break
        quotas[cat] += 1
        remainder -= 1
    for cat, rs in by_cat.items():
        rng.shuffle(rs)
        test.extend(rs[:quotas[cat]])
        train.extend(rs[quotas[cat]:])
    rng.shuffle(train)
    rng.shuffle(test)
    return train, test


def main():
    with open(DATA, encoding="utf-8") as f:
        df = list(csv.DictReader(f))
    print("dataset: %d tiket" % len(df))
    train, test = stratified_split(df)
    print("latih %d / uji %d" % (len(train), len(test)))

    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    Xtr = vec.fit_transform([r["text"] for r in train])
    Xte = vec.transform([r["text"] for r in test])
    print("fitur: %d" % Xtr.shape[1])

    heads = {}
    for name, col, classes in [("category", "category", CATEGORIES),
                               ("priority", "priority", PRIORITIES),
                               ("sentiment", "sentiment", SENTIMENTS)]:
        t0 = time.time()
        clf = LogisticRegression(max_iter=1000, C=10.0)
        clf.fit(Xtr, [r[col] for r in train])
        heads[name] = clf
        print("kepala %-9s latih %.1fs, kelas: %s"
              % (name, time.time() - t0, list(clf.classes_)))

    # akurasi cepat di held-out (angka final ada di evaluate.py)
    for name, col in [("category", "category"), ("priority", "priority"),
                      ("sentiment", "sentiment")]:
        pred = heads[name].predict(Xte)
        if name == "priority":
            pred = apply_urgent_rule([r["text"] for r in test], pred)
        acc = sum(1 for p, r in zip(pred, test) if p == r[col]) / len(test)
        print("held-out %-9s acc %.4f" % (name, acc))

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"vectorizer": vec, "heads": heads,
                 "urgent_markers": URGENT_MARKERS}, MODEL_DIR / "model.joblib")

    # ---- ekspor browser model (terkuantisasi) ----
    vocab = vec.vocabulary_
    browser = {
        "vocab": vocab,
        "idf": [round(float(v), 4) for v in vec.idf_],
        "heads": {},
        "urgent_markers": URGENT_MARKERS,
    }
    for name, clf in heads.items():
        browser["heads"][name] = {
            "classes": [str(c) for c in clf.classes_],
            "coef": [[round(float(v), 4) for v in row] for row in clf.coef_],
            "intercept": [round(float(v), 4) for v in clf.intercept_],
        }
    path = MODEL_DIR / "browser_model.json"
    path.write_text(json.dumps(browser, ensure_ascii=False), encoding="utf-8")
    print("browser_model.json: %.1f KB" % (path.stat().st_size / 1024))
    print("OK — model tersimpan di %s" % MODEL_DIR)


if __name__ == "__main__":
    main()
