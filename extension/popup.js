// popup.js — tombol manual dan ringkasan hasil terakhir.

async function minta(mode) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  chrome.runtime.sendMessage({ jenis: "minta-periksa", mode, tabId: tab.id });
  window.close();
}

document.getElementById("cepat").onclick = () => minta("cepat");
document.getElementById("dalam").onclick = () => minta("mendalam");

chrome.storage.local.get("hasilTerakhir", ({ hasilTerakhir: h }) => {
  if (!h) return;
  const el = document.getElementById("hasil");
  const p = document.createElement("p");
  p.textContent = "Hasil terakhir:";
  const lvl = document.createElement("div");
  lvl.className = "lvl " + h.tingkat;
  lvl.textContent = "Risiko " + h.tingkat.toUpperCase();
  const ul = document.createElement("ul");
  h.alasan.forEach(a => { const li = document.createElement("li"); li.textContent = a; ul.appendChild(li); });
  el.append(p, lvl, ul);
});
