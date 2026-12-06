// popup.js — pilihan tier, kode langganan Pro, sisa kuota, tombol manual, hasil terakhir.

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
const kode = document.getElementById("kode");
const tierAktif = () => radio.find(r => r.checked)?.value || "gratis";

function aturTampilan() {
  const pro = tierAktif() === "pro";
  document.getElementById("pro").hidden = !pro;
  document.getElementById("dalam").textContent = pro ? "Cek mendalam (1 kuota Pro)" : "Cek mendalam (pool screenshot)";
}

chrome.storage.local.get(["tier", "kodePro"], ({ tier = "gratis", kodePro = "" }) => {
  radio.forEach(r => (r.checked = r.value === tier));
  kode.value = kodePro;
  aturTampilan();
  cekKuota();
});
radio.forEach(r => (r.onchange = () => {
  chrome.storage.local.set({ tier: r.value });
  aturTampilan();
  cekKuota();
}));
kode.onchange = () => chrome.storage.local.set({ kodePro: kode.value.trim() }).then(cekKuota);

// ------------------------------------------------- server dan kuota
async function cekServer() {
  const el = document.getElementById("server");
  try {
    const s = await (await fetch(SERVER + "/")).json();
    const api = s.konektor_api.length ? `konektor API aktif: ${s.konektor_api.join(", ").toUpperCase()}` : "konektor API belum aktif";
    el.textContent = `Server terhubung · ${api}.`;
  } catch {
    el.textContent = "Server tidak terhubung (localhost:8000).";
  }
}

async function cekKuota() {
  const el = document.getElementById("kuota");
  if (tierAktif() !== "pro") return;
  if (!kode.value.trim()) { el.textContent = "Isi kode langganan untuk memakai kuota Pro."; return; }
  try {
    const r = await fetch(SERVER + "/kuota", { headers: { "X-Telisik-Key": kode.value.trim() } });
    const k = await r.json();
    el.textContent = r.ok ? `Sisa kuota bulan ini: ${k.sisa} dari ${k.batas} cek mendalam.` : k.detail;
  } catch {
    el.textContent = "";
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
