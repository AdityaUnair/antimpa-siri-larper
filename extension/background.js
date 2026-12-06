// background.js — dua tier.
//
// Gratis: Telisik TIDAK membaca isi halaman. Yang dikirim ke server hanya screenshot
//         yang diambil atas tindakan pengguna (pintasan / tombol), lalu dibaca dengan OCR.
//         Cek mendalam = pengguna menggulir sendiri ke komentar dan menambah screenshot
//         satu per satu ke "pool" (maksimal 10), lalu menekan "Analisis".
// Pro:    data diambil server lewat API resmi platform. Konektor yang tersedia baru X;
//         di platform lain Telisik otomatis memakai jalur Gratis (screenshot).

const SERVER = "http://localhost:8000";
const BATAS_POOL = 10;

const ambilSesi = async () => (await chrome.storage.session.get("sesi")).sesi || null;
const simpanSesi = sesi => chrome.storage.session.set({ sesi });
const ambilTier = async () => (await chrome.storage.local.get("tier")).tier || "gratis";
// platform yang sudah punya konektor tier Pro (lihat KONEKTOR_PRO di backend/main.py)
const adaKonektorPro = url => /^https?:\/\/(www\.|mobile\.)?(x|twitter)\.com\//.test(url) || /\/status\/\d+/.test(url);
const pakaiPro = async tab => (await ambilTier()) === "pro" && adaKonektorPro(tab.url || "");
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
  try {
    const r = await fetch(SERVER + jalur, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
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
  await kirim(tabId, { jenis: "pool", jumlah: sesi.pool.length, batas: BATAS_POOL, thumbs: sesi.pool, pesan });
}

// ------------------------------------------------------------------ alur
async function cekCepat(tab) {
  await pasangUI(tab.id);
  if (await pakaiPro(tab)) return cekPro(tab);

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

async function cekPro(tab) {
  await kirim(tab.id, { jenis: "status", pesan: "Mengambil unggahan dan balasan lewat X API…" });
  await panggil(tab.id, "/analyze/pro", { url: tab.url });
}

async function mulaiPool(tab) {
  await pasangUI(tab.id);
  if (await pakaiPro(tab)) return cekPro(tab);
  let sesi = await ambilSesi();
  if (!sesi || sesi.url !== tab.url) {
    // belum ada screenshot unggahan untuk halaman ini: ambil sekarang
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
  if (await pakaiPro(tab)) {
    return kirim(tab.id, { jenis: "gagal", pesan: "Mode Pro membaca balasan lewat X API, tidak perlu screenshot." });
  }
  let sesi = await ambilSesi();
  if (!sesi || sesi.url !== tab.url) return mulaiPool(tab);
  if (sesi.pool.length >= BATAS_POOL) return tampilPool(tab.id, sesi, `Pool penuh (${BATAS_POOL}). Tekan Analisis.`);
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
  if (!sesi || sesi.url !== tab.url) return mulaiPool(tab);
  if (!sesi.pool.length) return tampilPool(tab.id, sesi, "Tambahkan minimal satu screenshot komentar dulu.");
  await kirim(tab.id, { jenis: "status", pesan: `Membaca ${sesi.pool.length + 1} screenshot…` });
  await panggil(tab.id, "/analyze/gratis", { mode: "mendalam", url: tab.url, layar: sesi.layar, pool: sesi.pool });
}

async function kosongkanPool(tab) {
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
  "cek-mendalam": mulaiPool,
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
