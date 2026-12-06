// background.js — dua tier, berlaku di semua platform.
//
// Cek cepat  : selalu gratis. Satu screenshot layar yang diambil atas tindakan pengguna, dibaca OCR.
//              Telisik TIDAK membaca isi halaman dan TIDAK menggulir otomatis.
// Cek mendalam
//   Gratis   : pengguna menggulir sendiri ke komentar dan menambah screenshot satu per satu
//              ke pool (maks. 10), lalu menekan "Analisis".
//   Pro      : memakai 1 kuota umum, di platform apa pun. Sumber data dipilih otomatis:
//              - platform dengan konektor API resmi (sekarang X): unggahan, profil, hingga 200 balasan
//              - platform lain: pool screenshot hingga 30

const SERVER = "http://localhost:8000";
const BATAS_POOL = { gratis: 10, pro: 30 };

const ambilSesi = async () => (await chrome.storage.session.get("sesi")).sesi || null;
const simpanSesi = sesi => chrome.storage.session.set({ sesi });
const ambilSetelan = async () => {
  const { tier = "gratis", kodePro = "" } = await chrome.storage.local.get(["tier", "kodePro"]);
  return { tier, kodePro };
};
// platform yang sudah punya konektor API (lihat KONEKTOR_PRO di backend/main.py)
const adaKonektorApi = url => /^https?:\/\/(www\.|mobile\.)?(x|twitter)\.com\//.test(url) || /\/status\/\d+/.test(url);
const kirim = (tabId, pesan) => chrome.tabs.sendMessage(tabId, pesan).catch(() => null);

// content.js hanya berisi tampilan notifikasi, tidak membaca halaman
const pasangUI = tabId => chrome.scripting.executeScript({ target: { tabId }, files: ["content.js"] });

// sembunyikan notifikasi dulu supaya tidak ikut terfoto
async function potretLayar(tab) {
  await kirim(tab.id, { jenis: "sembunyi" });
  try {
    return await chrome.tabs.captureVisibleTab(tab.windowId, { format: "jpeg", quality: 85 });
  } finally {
    await kirim(tab.id, { jenis: "tampil" });
  }
}

async function panggil(tabId, jalur, isi) {
  const { kodePro } = await ambilSetelan();
  try {
    const r = await fetch(SERVER + jalur, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Telisik-Key": kodePro },
      body: JSON.stringify(isi)
    });
    const hasil = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(hasil.detail || `Server menolak permintaan (${r.status}).`);
    await chrome.storage.local.set({ hasilTerakhir: { ...hasil, url: isi.url, waktu: Date.now() } });
    await kirim(tabId, { jenis: "hasil", hasil });
  } catch (e) {
    const pesan = e instanceof TypeError
      ? "Server Telisik tidak terhubung. Pastikan backend berjalan di localhost:8000."
      : e.message;
    await kirim(tabId, { jenis: "gagal", pesan });
  }
}

async function tampilPool(tabId, sesi, pesan = "") {
  const { tier } = await ambilSetelan();
  await kirim(tabId, {
    jenis: "pool", tier, jumlah: sesi.pool.length, batas: BATAS_POOL[tier], thumbs: sesi.pool, pesan
  });
}

// ------------------------------------------------------------------ alur
async function cekCepat(tab) {
  await pasangUI(tab.id);
  let layar;
  try {
    layar = await potretLayar(tab);
  } catch (e) {
    return kirim(tab.id, { jenis: "gagal", pesan: "Screenshot gagal diambil. Tekan Alt+Shift+T di halaman unggahan." });
  }
  await simpanSesi({ url: tab.url, layar, pool: [] });
  await kirim(tab.id, { jenis: "status", pesan: "Membaca screenshot…" });
  await panggil(tab.id, "/analyze/gratis", { mode: "cepat", url: tab.url, layar });
}

async function cekMendalam(tab) {
  await pasangUI(tab.id);
  const { tier } = await ambilSetelan();
  if (tier === "pro" && adaKonektorApi(tab.url || "")) {
    await kirim(tab.id, { jenis: "status", pesan: "Cek mendalam Pro: mengambil unggahan dan balasan lewat API resmi…" });
    return panggil(tab.id, "/analyze/pro", { url: tab.url });
  }
  // platform tanpa konektor API (atau tier Gratis): pool screenshot
  let sesi = await ambilSesi();
  if (!sesi || sesi.url !== tab.url) {
    try {
      sesi = { url: tab.url, layar: await potretLayar(tab), pool: [] };
    } catch (e) {
      return kirim(tab.id, { jenis: "gagal", pesan: "Screenshot gagal diambil. Tekan Alt+Shift+T dulu di halaman unggahan." });
    }
    await simpanSesi(sesi);
  }
  await tampilPool(tab.id, sesi);
}

async function tambahScreenshot(tab) {
  await pasangUI(tab.id);
  const { tier } = await ambilSetelan();
  if (tier === "pro" && adaKonektorApi(tab.url || "")) {
    return kirim(tab.id, { jenis: "gagal", pesan: "Di platform ini cek mendalam Pro memakai API resmi, tidak perlu screenshot." });
  }
  const sesi = await ambilSesi();
  if (!sesi || sesi.url !== tab.url) return cekMendalam(tab);
  if (sesi.pool.length >= BATAS_POOL[tier]) {
    return tampilPool(tab.id, sesi, `Pool penuh (${BATAS_POOL[tier]}). Tekan Analisis.`);
  }
  try {
    sesi.pool.push(await potretLayar(tab));
  } catch (e) {
    return tampilPool(tab.id, sesi, "Screenshot gagal. Tekan Alt+Shift+S untuk mencoba lagi.");
  }
  await simpanSesi(sesi);
  await tampilPool(tab.id, sesi, "Screenshot ditambahkan.");
}

async function analisisPool(tab) {
  const sesi = await ambilSesi();
  if (!sesi || sesi.url !== tab.url) return cekMendalam(tab);
  if (!sesi.pool.length) return tampilPool(tab.id, sesi, "Tambahkan minimal satu screenshot komentar dulu.");
  const { tier } = await ambilSetelan();
  await kirim(tab.id, { jenis: "status", pesan: `Membaca ${sesi.pool.length + 1} screenshot…` });
  const isi = { mode: "mendalam", url: tab.url, layar: sesi.layar, pool: sesi.pool };
  await panggil(tab.id, tier === "pro" ? "/analyze/pro" : "/analyze/gratis", isi);
}

async function kosongkanPool() {
  const sesi = await ambilSesi();
  if (sesi) await simpanSesi({ ...sesi, pool: [] });
}

// ---------------------------------------------------------- pemicu
chrome.commands.onCommand.addListener(async cmd => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab) return;
  if (cmd === "cek-cepat") cekCepat(tab);
  if (cmd === "tambah-screenshot") tambahScreenshot(tab);
});

const AKSI = {
  "cek-cepat": cekCepat,
  "cek-mendalam": cekMendalam,
  "tambah-ss": tambahScreenshot,
  "analisis-pool": analisisPool,
  "kosongkan-pool": kosongkanPool
};

// dari tombol di notifikasi (content.js) atau popup
chrome.runtime.onMessage.addListener(async (msg, sender) => {
  const aksi = AKSI[msg.jenis];
  if (!aksi) return;
  const tab = sender.tab || (msg.tabId && (await chrome.tabs.get(msg.tabId)));
  if (tab) aksi(tab);
});
