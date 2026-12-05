// content.js — membaca unggahan di halaman (X atau halaman demo) dan menampilkan notifikasi.
// Disuntikkan ulang setiap pemeriksaan, jadi dibungkus agar hanya terpasang sekali.

if (!window.__telisik) {
  window.__telisik = true;

  // ------------------------------------------------------------ util angka
  // "1,2 rb" / "1.2K" / "3 jt" / "12" -> angka
  function keAngka(teks) {
    if (!teks) return null;
    const m = teks.replace(/\./g, "").replace(",", ".").match(/([\d.]+)\s*(rb|ribu|k|jt|juta|m)?/i);
    if (!m) return null;
    let n = parseFloat(m[1]);
    const s = (m[2] || "").toLowerCase();
    if (["rb", "ribu", "k"].includes(s)) n *= 1000;
    if (["jt", "juta", "m"].includes(s)) n *= 1000000;
    return Math.round(n);
  }

  const angkaTombol = (el, testid) => {
    const b = el.querySelector(`[data-testid="${testid}"]`);
    return b ? keAngka(b.getAttribute("aria-label") || b.innerText) : null;
  };

  // ------------------------------------------------- cari unggahan utama
  function unggahanUtama() {
    const semua = [...document.querySelectorAll('article[data-testid="tweet"]')];
    if (!semua.length) return { utama: null, semua };
    const id = (location.pathname.match(/status\/(\d+)/) || [])[1];
    const utama = (id && semua.find(a => a.querySelector(`a[href*="/status/${id}"] time`))) || semua[0];
    return { utama, semua };
  }

  function teksKomentar(semua, utama) {
    const i = semua.indexOf(utama);
    return semua.slice(i + 1)
      .map(a => a.querySelector('[data-testid="tweetText"]'))
      .filter(Boolean)
      .map(t => t.innerText.trim())
      .filter(t => t.length > 1);
  }

  // ------------------------------------- mode mendalam: muat komentar lagi
  // X membuang elemen yang sudah lewat layar, jadi komentar dikumpulkan sambil menggulir.
  async function kumpulkanKomentar(batas = 200, batasDetik = 25) {
    const terkumpul = new Set();
    const mulai = Date.now();
    let tanpaTambahan = 0;
    while (terkumpul.size < batas && (Date.now() - mulai) / 1000 < batasDetik && tanpaTambahan < 4) {
      const { utama, semua } = unggahanUtama();
      const sebelum = terkumpul.size;
      teksKomentar(semua, utama).forEach(t => terkumpul.add(t));
      tanpaTambahan = terkumpul.size === sebelum ? tanpaTambahan + 1 : 0;
      tampilStatus(`Memuat komentar… (${terkumpul.size})`);
      window.scrollBy(0, window.innerHeight * 0.9);
      await new Promise(r => setTimeout(r, 1200));
    }
    window.scrollTo(0, 0);
    return [...terkumpul].slice(0, batas);
  }

  // ----------------------------------------------------- baca halaman
  async function bacaHalaman(mode) {
    const { utama, semua } = unggahanUtama();
    if (!utama) return null;
    const teksEl = utama.querySelector('[data-testid="tweetText"]');
    const namaEl = utama.querySelector('[data-testid="User-Name"]');
    const baris = namaEl ? namaEl.innerText.split("\n").map(s => s.trim()).filter(Boolean) : [];

    const komentar = mode === "mendalam" ? await kumpulkanKomentar() : teksKomentar(semua, utama).slice(0, 50);

    return {
      url: location.href,
      teks: teksEl ? teksEl.innerText : "",
      nama: baris[0] || "",
      handle: baris.find(s => s.startsWith("@")) || "",
      // X tidak menampilkan jumlah pengikut di halaman unggahan; halaman demo menyediakannya.
      pengikut: namaEl && namaEl.dataset.followers ? Number(namaEl.dataset.followers) : null,
      tanggal_dibuat: namaEl && namaEl.dataset.joined ? namaEl.dataset.joined : null,
      jumlah_komentar: angkaTombol(utama, "reply"),
      dibagikan: angkaTombol(utama, "retweet"),
      suka: angkaTombol(utama, "like"),
      komentar,
      tautan: teksEl ? [...teksEl.querySelectorAll("a")].map(a => a.innerText + " " + a.href) : [],
      gambar: [...utama.querySelectorAll('[data-testid="tweetPhoto"] img')].map(i => i.src)
    };
  }

  // ------------------------------------------------------ notifikasi
  let host, root;
  function kotak() {
    if (host && document.body.contains(host)) return root;
    host = document.createElement("div");
    host.style.cssText = "position:fixed;top:16px;right:16px;z-index:2147483647;";
    document.body.appendChild(host);
    root = host.attachShadow({ mode: "open" });
    return root;
  }

  const GAYA = `
    <style>
      .t{width:320px;background:#fff;color:#16181d;border:2px solid #16181d;border-radius:10px;
         padding:14px 16px;font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
         box-shadow:0 8px 24px rgba(0,0,0,.18)}
      .nama{font-weight:600;font-size:13px;color:#4a4f59}
      .lvl{font-size:19px;font-weight:700;margin:2px 0 6px}
      .tinggi{color:#b42318}.sedang{color:#b54708}.rendah{color:#067647}
      ul{margin:4px 0 8px;padding-left:18px} li{margin:2px 0}
      .kecil{font-size:12px;color:#4a4f59}
      .tombol{display:flex;gap:8px;margin-top:10px}
      button{flex:1;font:inherit;font-size:13px;padding:7px 8px;border:1px solid #16181d;
             background:#fff;border-radius:6px;cursor:pointer;min-height:36px}
      button:hover{background:#f2f2ef}
      .baris{display:flex;align-items:center;gap:8px;margin:4px 0;font-size:12.5px}
      .baris span{width:92px}
      .bar{flex:1;height:8px;border:1px solid #8a8f98;border-radius:4px;overflow:hidden}
      .isi{height:100%;background:#4a4f59}
      .na{font-size:11.5px;color:#8a8f98;flex:1}
    </style>`;

  function tampilStatus(pesan) {
    kotak().innerHTML = GAYA + `<div class="t" role="status"><div class="nama">Telisik</div>
      <div>${pesan}</div></div>`;
  }

  function tampilGagal(pesan) {
    kotak().innerHTML = GAYA + `<div class="t" role="alert"><div class="nama">Telisik</div>
      <div>${pesan}</div><div class="tombol"><button id="tutup">Tutup</button></div></div>`;
    root.getElementById("tutup").onclick = () => host.remove();
  }

  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function tampilHasil(h) {
    const detail = h.sinyal.map(s => s.skor === null
      ? `<div class="baris"><span>${esc(s.nama)}</span><div class="na">tidak tersedia</div></div>`
      : `<div class="baris" title="${esc(s.alasan)}"><span>${esc(s.nama)}</span>
           <div class="bar"><div class="isi" style="width:${Math.round(s.skor * 100)}%"></div></div></div>`
    ).join("");
    const mendalam = h.mode === "mendalam";
    kotak().innerHTML = GAYA + `
      <div class="t" role="alert">
        <div class="nama">Telisik ${mendalam ? "· hasil diperbarui" : ""}</div>
        <div class="lvl ${h.tingkat}">Risiko ${h.tingkat.toUpperCase()}</div>
        <ul>${h.alasan.map(a => `<li>${esc(a)}</li>`).join("")}</ul>
        <div class="kecil">Dinilai dari ${Math.round(h.keyakinan * 7)} dari 7 sinyal · ${h.waktu_detik} dtk</div>
        <div class="kecil">Penilaian risiko, bukan vonis. Keputusan tetap di tanganmu.</div>
        <div id="detail" hidden style="margin-top:8px">${detail}</div>
        <div class="tombol">
          <button id="lihat">Lihat detail</button>
          ${mendalam ? "" : '<button id="dalam">Cek mendalam</button>'}
          <button id="tutup">Tutup</button>
        </div>
      </div>`;
    root.getElementById("lihat").onclick = e => {
      const d = root.getElementById("detail");
      d.hidden = !d.hidden;
      e.target.textContent = d.hidden ? "Lihat detail" : "Sembunyikan";
    };
    if (!mendalam) root.getElementById("dalam").onclick = () =>
      chrome.runtime.sendMessage({ jenis: "minta-periksa", mode: "mendalam" });
    root.getElementById("tutup").onclick = () => host.remove();
  }

  // ------------------------------------------------------- pesan masuk
  chrome.runtime.onMessage.addListener((msg, _sender, balas) => {
    if (msg.jenis === "status") {
      tampilStatus(msg.mode === "mendalam" ? "Pemeriksaan mendalam berjalan (hingga 30 detik)…" : "Sedang memeriksa…");
      balas(true);
    } else if (msg.jenis === "baca") {
      bacaHalaman(msg.mode).then(balas);
      return true; // balasan asinkron
    } else if (msg.jenis === "hasil") {
      tampilHasil(msg.hasil);
      balas(true);
    } else if (msg.jenis === "gagal") {
      tampilGagal(msg.pesan);
      balas(true);
    }
  });
}
