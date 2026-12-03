/* WarungDesk demo — triase + draf 100% client-side, tanpa server/API key.
   Model: TF-IDF (word 1-2 gram) + LogisticRegression, bobot dari
   model/browser_model.json (disematkan di data.js agar jalan dari file://).
   KB: 48 artikel (data.js). Tidak ada pengiriman otomatis — draf hanya
   masuk antrean persetujuan di halaman ini. */
(function () {
  "use strict";
  var errEl = document.getElementById("err");

  function tokenize(text) {
    var m = text.toLowerCase().match(/[a-z0-9]+/g);
    return m || [];
  }

  /* ---------- triase (replika sklearn TfidfVectorizer + LR) ---------- */
  function vectorize(text, model) {
    var toks = tokenize(text);
    var feats = toks.slice();
    for (var i = 0; i < toks.length - 1; i++) feats.push(toks[i] + " " + toks[i + 1]);
    var counts = {};
    feats.forEach(function (f) {
      if (f in model.vocab) counts[model.vocab[f]] = (counts[model.vocab[f]] || 0) + 1;
    });
    var x = {};
    Object.keys(counts).forEach(function (idx) {
      var tf = 1 + Math.log(counts[idx]);
      x[idx] = tf * model.idf[idx];
    });
    var norm = Math.sqrt(Object.keys(x).reduce(function (s, k) { return s + x[k] * x[k]; }, 0)) || 1;
    Object.keys(x).forEach(function (k) { x[k] /= norm; });
    return x;
  }

  function predictHead(x, head) {
    var best = -1, bestScore = -Infinity, scores = [];
    head.classes.forEach(function (cls, ci) {
      var s = head.intercept[ci];
      Object.keys(x).forEach(function (idx) { s += head.coef[ci][idx] * x[idx]; });
      scores.push(s);
      if (s > bestScore) { bestScore = s; best = ci; }
    });
    var mx = Math.max.apply(null, scores);
    var exps = scores.map(function (s) { return Math.exp(s - mx); });
    var sum = exps.reduce(function (a, b) { return a + b; }, 0);
    return { label: head.classes[best], confidence: exps[best] / sum };
  }

  function triage(text, model) {
    var x = vectorize(text, model);
    var cat = predictHead(x, model.heads.category);
    var pri = predictHead(x, model.heads.priority);
    var sen = predictHead(x, model.heads.sentiment);
    var low = text.toLowerCase();
    var priority = pri.label;
    model.urgent_markers.forEach(function (m) { if (low.indexOf(m) !== -1) priority = "urgent"; });
    return { category: cat.label, confidence: cat.confidence, priority: priority, sentiment: sen.label };
  }

  /* ---------- retrieval KB (TF-IDF cosine, utamakan kategori sama) ---------- */
  var kbVec = null, kbMat = null;
  function buildKb() {
    var vocab = {}, df = {}, docs = [];
    KB.forEach(function (a) {
      var toks = tokenize(a.title + " " + a.body);
      var feats = toks.slice();
      for (var i = 0; i < toks.length - 1; i++) feats.push(toks[i] + " " + toks[i + 1]);
      var seen = {};
      feats.forEach(function (f) { if (!seen[f]) { seen[f] = 1; df[f] = (df[f] || 0) + 1; } });
      docs.push(feats);
    });
    Object.keys(df).forEach(function (f, i) { vocab[f] = i; });
    var N = KB.length;
    kbVec = { vocab: vocab, idf: {} };
    Object.keys(df).forEach(function (f) { kbVec.idf[vocab[f]] = Math.log((1 + N) / (1 + df[f])) + 1; });
    kbMat = docs.map(function (feats) {
      var counts = {};
      feats.forEach(function (f) { if (f in vocab) counts[vocab[f]] = (counts[vocab[f]] || 0) + 1; });
      var x = {};
      Object.keys(counts).forEach(function (idx) { x[idx] = (1 + Math.log(counts[idx])) * kbVec.idf[idx]; });
      var norm = Math.sqrt(Object.keys(x).reduce(function (s, k) { return s + x[k] * x[k]; }, 0)) || 1;
      Object.keys(x).forEach(function (k) { x[k] /= norm; });
      return x;
    });
  }

  function retrieveKb(text, category, topN) {
    var q = vectorize(text, { vocab: kbVec.vocab, idf: kbVec.idf });
    var scored = kbMat.map(function (doc, i) {
      var dot = 0;
      Object.keys(q).forEach(function (k) { if (doc[k]) dot += q[k] * doc[k]; });
      return { i: i, score: dot };
    });
    scored.sort(function (a, b) {
      var ca = KB[a.i].category === category ? 0 : 1;
      var cb = KB[b.i].category === category ? 0 : 1;
      return ca - cb || b.score - a.score;
    });
    return scored.slice(0, topN).map(function (s) {
      return { id: KB[s.i].id, title: KB[s.i].title, category: KB[s.i].category, score: s.score };
    });
  }

  /* ---------- draf balasan ---------- */
  var TEMPLATES = {
    tagihan: "Terima kasih sudah menghubungi KasirKu, {name}. Kami sudah memeriksa tagihan Anda{order_phrase}{nominal_phrase}. Rincian tagihan dapat dicek di menu Langganan > Tagihan. Jika ada biaya yang tidak sesuai, tim kami akan membantu mencocokkannya.",
    bug_kasir: "Mohon maaf atas kendala di kasir, {name}. Kami memahami ini mengganggu operasional toko Anda{order_phrase} — selisih{nominal_phrase} perlu segera dicocokkan. Silakan coba langkah pada panduan di bawah ini, dan jika masih bermasalah kirimkan tangkapan layar error agar tim teknis kami bisa membantu lebih lanjut.",
    stok: "Terima kasih atas laporannya, {name}. Selisih stok biasanya dapat diperbaiki dengan stok opname{nominal_phrase}. Silakan ikuti panduan di bawah ini untuk mencocokkan stok di aplikasi dengan stok fisik di gudang.",
    pengiriman: "Mohon maaf atas keterlambatan pengiriman{order_phrase}, {name}. Kami sedang memeriksa status paket Anda ke kurir. Silakan lacak pesanan dengan nomor resi di menu Pesanan > Detail.",
    akun: "Mohon maaf atas kendala akses akun, {name}. Demi keamanan, jangan bagikan password atau kode OTP ke siapa pun. Silakan ikuti panduan di bawah ini untuk memulihkan akses akun Anda.",
    fitur: "Terima kasih atas usulannya, {name}! Masukan seperti ini membantu kami memprioritaskan pengembangan KasirKu. Usulan Anda sudah kami catat dan akan dipertimbangkan untuk pembaruan berikutnya."
  };

  function extractSlots(text) {
    var m = text.match(/\b(Bu|Pak|Mbak|Mas)\s+[A-Z][a-z]+/);
    var o = text.match(/ORD-\d{4}/);
    var n = text.match(/Rp\s?[\d.]+/);
    return { name: m ? m[0] : "Bapak/Ibu", order: o ? o[0] : null, nominal: n ? n[0] : null };
  }

  function draftReply(text) {
    var t = triage(text, BROWSER_MODEL);
    var cites = retrieveKb(text, t.category, 3);
    var slots = extractSlots(text);
    var orderPhrase = slots.order ? " untuk pesanan " + slots.order : "";
    var nominalPhrase = slots.nominal ? " sebesar " + slots.nominal : "";
    var body = TEMPLATES[t.category]
      .replace("{name}", slots.name)
      .replace("{order_phrase}", orderPhrase)
      .replace("{nominal_phrase}", nominalPhrase);
    var steps = cites.map(function (c) { return "- " + c.title; }).join("\n");
    var draft = body + "\n\nPanduan terkait:\n" + steps +
      "\n\nBalasan ini masih DRAF dan menunggu persetujuan Anda sebelum dikirim.";
    return { triage: t, citations: cites, slots: slots, draft: draft };
  }

  /* ---------- UI ---------- */
  var EXAMPLES = {
    tagihan: "tagihan langganan bulan ini naik jadi Rp 150.000 padahal paket saya yang lama",
    bug_kasir: "saldo kasir tidak cocok Rp 50.000 setelah tutup toko semalam",
    stok: "stok gula habis tapi di aplikasi masih 10, pelanggan kecewa",
    pengiriman: "pesanan ORD-4521 sudah 3 hari belum sampai, pelanggan sudah menunggu",
    akun: "saya lupa password akun, email reset tidak masuk-masuk",
    fitur: "bisakah ditambahkan laporan penjualan harian dalam bentuk PDF"
  };
  var CAT_LABEL = { tagihan: "Tagihan", bug_kasir: "Bug Kasir", stok: "Stok", pengiriman: "Pengiriman", akun: "Akun", fitur: "Fitur" };
  var PRIO_LABEL = { urgent: "Urgent", tinggi: "Tinggi", normal: "Normal", rendah: "Rendah" };
  var outbox = [];

  function el(id) { return document.getElementById(id); }

  function render(result) {
    var t = result.triage;
    el("r-category").textContent = CAT_LABEL[t.category] || t.category;
    el("r-category").className = "badge cat-" + t.category;
    el("r-priority").textContent = PRIO_LABEL[t.priority] || t.priority;
    el("r-priority").className = "badge prio-" + t.priority;
    el("r-sentiment").textContent = t.sentiment;
    el("r-confidence").textContent = (t.confidence * 100).toFixed(1) + "%";
    el("conf-fill").style.width = (t.confidence * 100).toFixed(1) + "%";
    el("draft-text").textContent = result.draft;
    var cites = el("citations");
    cites.innerHTML = "";
    result.citations.forEach(function (c) {
      var li = document.createElement("li");
      li.textContent = "[" + c.id + "] " + c.title + " — skor " + c.score.toFixed(3);
      cites.appendChild(li);
    });
    el("result").style.display = "block";
    el("queue-btn").style.display = "inline-block";
  }

  function runTriage() {
    var text = el("ticket-input").value.trim();
    if (!text) { errEl.textContent = "Tulis dulu isi tiketnya."; return; }
    errEl.textContent = "";
    var t0 = performance.now();
    var result = draftReply(text);
    var ms = performance.now() - t0;
    el("r-latency").textContent = ms.toFixed(1) + " ms (di browser ini)";
    render(result);
    window.__lastResult = { text: text, result: result };
  }

  function queueDraft() {
    var last = window.__lastResult;
    if (!last) return;
    outbox.push({ text: last.text, draft: last.result.draft, status: "draft" });
    el("outbox-count").textContent = outbox.length;
    el("outbox-list").innerHTML = outbox.map(function (o, i) {
      return "<li><b>#" + (i + 1) + " [DRAF]</b> " + escapeHtml(o.text.slice(0, 80)) + "</li>";
    }).join("");
    el("queue-note").textContent = "Draf masuk antrean persetujuan. Tidak ada yang terkirim otomatis — manusia yang menyetujui.";
  }

  function escapeHtml(s) {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function init() {
    try {
      if (typeof BROWSER_MODEL === "undefined" || typeof KB === "undefined") throw new Error("data.js tidak termuat");
      buildKb();
      el("model-status").textContent = "Model siap: TF-IDF + LogisticRegression (" +
        Object.keys(BROWSER_MODEL.vocab).length + " fitur, " + KB.length +
        " artikel KB) — jalan 100% di browser, $0 API.";
      document.querySelectorAll("[data-example]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          el("ticket-input").value = EXAMPLES[btn.getAttribute("data-example")];
          runTriage();
        });
      });
      el("triage-btn").addEventListener("click", runTriage);
      el("queue-btn").addEventListener("click", queueDraft);
      el("ticket-input").addEventListener("keydown", function (e) {
        if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) runTriage();
      });
      document.title = "WARUNGDESK_DEMO_OK";
    } catch (e) {
      errEl.textContent = "Gagal memuat demo: " + e.message;
      console.error(e);
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
