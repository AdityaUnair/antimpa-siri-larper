// content.js — HANYA tampilan notifikasi. Tidak membaca isi halaman, tidak menggulir otomatis.
// Disuntikkan ulang setiap pemeriksaan, jadi dibungkus agar hanya terpasang sekali.

if (!window.__telisik) {
  window.__telisik = true;

  let host, root;
  function kotak() {
    if (host && document.body.contains(host)) return root;
    host = document.createElement("div");
    host.style.cssText = "position:fixed;top:16px;right:16px;z-index:2147483647;";
    document.body.appendChild(host);
    root = host.attachShadow({ mode: "open" });
    return root;
  }
  const tutup = () => host && host.remove();
  const minta = jenis => chrome.runtime.sendMessage({ jenis });
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const GAYA = `
    <style>
      .t{width:330px;background:#fff;color:#16181d;border:2px solid #16181d;border-radius:10px;
         padding:14px 16px;font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
         box-shadow:0 8px 24px rgba(0,0,0,.18)}
      .nama{font-weight:600;font-size:13px;color:#4a4f59}
      .lvl{font-size:19px;font-weight:700;margin:2px 0 6px}
      .tinggi{color:#b42318}.sedang{color:#b54708}.rendah{color:#067647}
      ul{margin:4px 0 8px;padding-left:18px} li{margin:2px 0}
      .kecil{font-size:12px;color:#4a4f59}
      .tombol{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
      button{flex:1;font:inherit;font-size:13px;padding:7px 8px;border:1px solid #16181d;
             background:#fff;border-radius:6px;cursor:pointer;min-height:36px}
      button:hover{background:#f2f2ef}
      button.utama{background:#16181d;color:#fff}
      button:disabled{opacity:.45;cursor:default}
      .baris{display:flex;align-items:center;gap:8px;margin:4px 0;font-size:12.5px}
      .baris span{width:92px}
      .bar{flex:1;height:8px;border:1px solid #8a8f98;border-radius:4px;overflow:hidden}
      .isi{height:100%;background:#4a4f59}
      .na{font-size:11.5px;color:#8a8f98;flex:1}
      .jumlah{font-size:22px;font-weight:700}
      .thumbs{display:flex;gap:4px;flex-wrap:wrap;margin:6px 0}
      .thumbs img{width:52px;height:34px;object-fit:cover;object-position:top;border:1px solid #8a8f98;border-radius:3px}
      .pesan{font-size:12.5px;color:#067647;min-height:1em}
    </style>`;

  function tampilStatus(pesan) {
    kotak().innerHTML = GAYA + `<div class="t" role="status"><div class="nama">Telisik</div>
      <div>${esc(pesan)}</div></div>`;
  }

  function tampilGagal(pesan) {
    kotak().innerHTML = GAYA + `<div class="t" role="alert"><div class="nama">Telisik</div>
      <div>${esc(pesan)}</div><div class="tombol"><button id="tutup">Tutup</button></div></div>`;
    root.getElementById("tutup").onclick = tutup;
  }

  function sumber(h) {
    const jalur = h.sumber_data === "api"
      ? `API resmi ${h.platform === "x" ? "X" : h.platform} · ${h.jumlah_komentar_dibaca} balasan dibaca`
      : `dari ${h.jumlah_screenshot} screenshot · ${h.jumlah_komentar_dibaca} komentar terbaca`;
    if (h.tier === "pro") return `Pro · ${jalur} · sisa kuota ${h.kuota.sisa}/${h.kuota.batas}`;
    return `Gratis · ${jalur}`;
  }

  function tampilHasil(h) {
    const detail = h.sinyal.map(s => s.skor === null
      ? `<div class="baris"><span>${esc(s.nama)}</span><div class="na">tidak tersedia</div></div>`
      : `<div class="baris" title="${esc(s.alasan)}"><span>${esc(s.nama)}</span>
           <div class="bar"><div class="isi" style="width:${Math.round(s.skor * 100)}%"></div></div></div>`
    ).join("");
    const bisaDalam = h.mode === "cepat";
    kotak().innerHTML = GAYA + `
      <div class="t" role="alert">
        <div class="nama">Telisik ${h.mode === "mendalam" ? "· hasil mendalam" : ""}</div>
        <div class="lvl ${h.tingkat}">Risiko ${h.tingkat.toUpperCase()}</div>
        <ul>${h.alasan.map(a => `<li>${esc(a)}</li>`).join("")}</ul>
        <div class="kecil">${esc(sumber(h))}</div>
        <div class="kecil">Dinilai dari ${Math.round(h.keyakinan * 7)} dari 7 sinyal · ${h.waktu_detik} dtk</div>
        <div class="kecil">Penilaian risiko, bukan vonis. Keputusan tetap di tanganmu.</div>
        <div id="detail" hidden style="margin-top:8px">${detail}</div>
        <div class="tombol">
          <button id="lihat">Lihat detail</button>
          ${bisaDalam ? '<button id="dalam">Cek mendalam</button>' : ""}
          <button id="tutup">Tutup</button>
        </div>
      </div>`;
    root.getElementById("lihat").onclick = e => {
      const d = root.getElementById("detail");
      d.hidden = !d.hidden;
      e.target.textContent = d.hidden ? "Lihat detail" : "Sembunyikan";
    };
    if (bisaDalam) root.getElementById("dalam").onclick = () => minta("cek-mendalam");
    root.getElementById("tutup").onclick = tutup;
  }

  // panel pool screenshot (cek mendalam tier Gratis)
  function tampilPool({ tier, jumlah, batas, thumbs, pesan }) {
    const pro = tier === "pro";
    kotak().innerHTML = GAYA + `
      <div class="t" role="dialog" aria-label="Pool screenshot komentar">
        <div class="nama">Telisik · cek mendalam (${pro ? "Pro" : "Gratis"})</div>
        <div class="kecil">Gulir sendiri ke bagian komentar, lalu tambahkan screenshot satu per satu.
          Telisik hanya membaca apa yang kamu screenshot.</div>
        <div style="margin-top:8px"><span class="jumlah">${jumlah}</span> / ${batas} screenshot komentar</div>
        <div class="thumbs">${thumbs.map(t => `<img src="${t}" alt="">`).join("")}</div>
        <div class="pesan" role="status">${esc(pesan || "")}</div>
        <div class="tombol">
          <button id="tambah" ${jumlah >= batas ? "disabled" : ""}>Tambah screenshot</button>
          <button id="analisis" class="utama" ${jumlah ? "" : "disabled"}>Analisis${jumlah ? ` (${jumlah})` : ""}${pro ? " · 1 kuota" : ""}</button>
        </div>
        <div class="tombol">
          <button id="kosong" ${jumlah ? "" : "disabled"}>Kosongkan</button>
          <button id="tutup">Tutup</button>
        </div>
        <div class="kecil" style="margin-top:6px">Pintasan: Alt + Shift + S untuk menambah screenshot.</div>
      </div>`;
    root.getElementById("tambah").onclick = () => minta("tambah-ss");
    root.getElementById("analisis").onclick = () => minta("analisis-pool");
    root.getElementById("kosong").onclick = () => {
      minta("kosongkan-pool");
      tampilPool({ tier, jumlah: 0, batas, thumbs: [], pesan: "Pool dikosongkan." });
    };
    root.getElementById("tutup").onclick = tutup;
  }

  // tunggu dua frame agar notifikasi benar-benar hilang dari layar sebelum difoto
  const duaFrame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));

  chrome.runtime.onMessage.addListener((msg, _sender, balas) => {
    if (msg.jenis === "sembunyi") {
      if (host) host.style.visibility = "hidden";
      duaFrame().then(() => balas(true));
      return true; // balasan asinkron
    }
    if (msg.jenis === "tampil") { if (host) host.style.visibility = ""; }
    else if (msg.jenis === "status") tampilStatus(msg.pesan);
    else if (msg.jenis === "hasil") tampilHasil(msg.hasil);
    else if (msg.jenis === "gagal") tampilGagal(msg.pesan);
    else if (msg.jenis === "pool") tampilPool(msg);
    balas(true);
  });
}
