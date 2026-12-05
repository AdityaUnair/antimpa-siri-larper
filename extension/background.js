// background.js — menerima pintasan, menjalankan pembaca halaman, memanggil backend,
// lalu menampilkan notifikasi di halaman.

const API = "http://localhost:8000/analyze";

async function periksa(tabId, mode) {
  // 1) tampilkan status "memeriksa"
  await chrome.scripting.executeScript({ target: { tabId }, files: ["content.js"] });
  await chrome.tabs.sendMessage(tabId, { jenis: "status", mode });

  // 2) baca halaman (mode mendalam: muat komentar tambahan dulu)
  const data = await chrome.tabs.sendMessage(tabId, { jenis: "baca", mode });
  if (!data || !data.teks) {
    await chrome.tabs.sendMessage(tabId, {
      jenis: "gagal",
      pesan: "Unggahan tidak ditemukan. Buka halaman satu unggahan di X, lalu coba lagi."
    });
    return;
  }

  // 3) kirim ke backend
  let hasil;
  try {
    const r = await fetch(API, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...data, mode })
    });
    hasil = await r.json();
  } catch (e) {
    await chrome.tabs.sendMessage(tabId, {
      jenis: "gagal",
      pesan: "Server Telisik tidak terhubung. Pastikan backend berjalan di localhost:8000."
    });
    return;
  }

  // 4) simpan untuk panel detail, lalu tampilkan notifikasi
  await chrome.storage.local.set({ hasilTerakhir: { ...hasil, url: data.url, waktu: Date.now() } });
  await chrome.tabs.sendMessage(tabId, { jenis: "hasil", hasil });
}

chrome.commands.onCommand.addListener(async (cmd) => {
  if (cmd !== "cek-cepat") return;
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab) periksa(tab.id, "cepat");
});

// dari tombol "Cek mendalam" di notifikasi atau popup
chrome.runtime.onMessage.addListener((msg, sender) => {
  if (msg.jenis === "minta-periksa") {
    const tabId = msg.tabId || (sender.tab && sender.tab.id);
    if (tabId) periksa(tabId, msg.mode || "cepat");
  }
});
