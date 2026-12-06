// popup.js — pilihan tier, tombol manual, dan ringkasan hasil terakhir.

const SERVER = "http://localhost:8000";

async function minta(jenis) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  chrome.runtime.sendMessage({ jenis, tabId: tab.id });
  window.close();
}
document.getElementById("cepat").onclick = () => minta("cek-cepat");
document.getElementById("dalam").onclick = () => minta("cek-mendalam");

// ------------------------------------------------------------- tier
const radio = [...document.querySelectorAll('input[name="tier"]')];
function aturLabel(tier) {
  document.getElementById("dalam").textContent =
    tier === "pro" ? "Cek mendalam (API resmi, hingga 200 balasan)" : "Cek mendalam (pool screenshot komentar)";
}
chrome.storage.local.get("tier", ({ tier = "gratis" }) => {
  radio.forEach(r => (r.checked = r.value === tier));
  aturLabel(tier);
});
radio.forEach(r => (r.onchange = () => {
  chrome.storage.local.set({ tier: r.value });
  aturLabel(r.value);
  cekServer();
}));

// ----------------------------------------------------- status server
async function cekServer() {
  const el = document.getElementById("server");
  try {
    const s = await (await fetch(SERVER + "/")).json();
    const pro = radio.find(r => r.checked)?.value === "pro";
    el.textContent = pro && !s.pro
      ? "Server terhubung, tetapi mode Pro belum aktif (X_BEARER_TOKEN belum diisi)."
      : "Server terhubung.";
  } catch {
    el.textContent = "Server tidak terhubung (localhost:8000).";
  }
}
cekServer();

// ---------------------------------------------------- hasil terakhir
chrome.storage.local.get("hasilTerakhir", ({ hasilTerakhir: h }) => {
  if (!h) return;
  const el = document.getElementById("hasil");
  const p = document.createElement("p");
  p.textContent = `Hasil terakhir (${h.tier === "pro" ? "Pro" : "Gratis"}):`;
  const lvl = document.createElement("div");
  lvl.className = "lvl " + h.tingkat;
  lvl.textContent = "Risiko " + h.tingkat.toUpperCase();
  const ul = document.createElement("ul");
  h.alasan.forEach(a => { const li = document.createElement("li"); li.textContent = a; ul.appendChild(li); });
  el.append(p, lvl, ul);
});
