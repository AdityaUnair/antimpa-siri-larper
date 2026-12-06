"""
ocr.py — tier Gratis: membaca unggahan dan komentar dari screenshot yang diambil pengguna.
Tidak bergantung pada struktur halaman, jadi dipakai untuk semua platform
(X, Threads, Instagram, Facebook, TikTok, YouTube, atau screenshot grup WhatsApp).

Tidak ada pembacaan halaman lewat script. Screenshot diambil pengguna sendiri
(pintasan atau tombol "Tambah screenshot"), lalu teksnya dibaca dengan Tesseract.

Kebutuhan: program Tesseract + paket bahasa Indonesia (ind).
"""

import base64
import io
import re

import pytesseract
from PIL import Image

HANDLE = re.compile(r"@[A-Za-z0-9_.]{2,30}")
DOMAIN = re.compile(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)+\.(?:com|co\.id|id|net|org|go\.id|example)\S*", re.I)
ANGKA = r"(\d[\d.,]*\s*(?:rb|ribu|k|jt|juta|m)?)"
POLA_INTERAKSI = {
    "jumlah_komentar": re.compile(ANGKA + r"\s*(?:balasan|replies|reply|komentar|comments?)\b", re.I),
    "dibagikan": re.compile(ANGKA + r"\s*(?:posting ulang|kali dibagikan|dibagikan|bagikan|reposts?|retweets?|shares?)\b", re.I),
    "suka": re.compile(ANGKA + r"\s*(?:suka|likes?|reaksi|reactions?)\b", re.I),
}
# teks antarmuka yang bukan bagian unggahan/komentar
DERAU = [
    "halaman demo", "gulir untuk memuat", "semua balasan sudah dimuat", "post your reply",
    "posting balasan", "show more replies", "tampilkan balasan", "relevant", "most relevant",
    "who can reply", "translate post", "terjemahkan",
]


def _ke_angka(teks: str):
    m = re.match(r"([\d.,]+)\s*(rb|ribu|k|jt|juta|m)?", teks.strip(), re.I)
    if not m:
        return None
    angka = m.group(1).replace(".", "").replace(",", ".")
    try:
        n = float(angka)
    except ValueError:
        return None
    s = (m.group(2) or "").lower()
    if s in ("rb", "ribu", "k"):
        n *= 1000
    if s in ("jt", "juta", "m"):
        n *= 1_000_000
    return int(round(n))


def dari_data_url(data_url: str) -> Image.Image:
    b64 = data_url.split(",", 1)[1] if "," in data_url else data_url
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")


def blok_teks(gambar: Image.Image) -> list[str]:
    """OCR lalu kelompokkan per paragraf (urutan atas ke bawah)."""
    if gambar.width < 1600:  # perbesar agar teks kecil terbaca
        gambar = gambar.resize((gambar.width * 2, gambar.height * 2))
    d = pytesseract.image_to_data(gambar, lang="ind+eng", output_type=pytesseract.Output.DICT)
    kelompok, urutan = {}, []
    for i, kata in enumerate(d["text"]):
        kata = kata.strip()
        if not kata or float(d["conf"][i]) < 30:
            continue
        kunci = (d["block_num"][i], d["par_num"][i])
        if kunci not in kelompok:
            kelompok[kunci] = []
            urutan.append(kunci)
        kelompok[kunci].append(kata)
    hasil = []
    for k in urutan:
        t = " ".join(kelompok[k]).strip()
        if t and not any(n in t.lower() for n in DERAU):
            hasil.append(t)
    return hasil


def _layak(t: str) -> bool:
    """Buang hasil OCR yang berupa sampah (mis. dari foto atau ikon)."""
    token = re.findall(r"[^\W\d_]+", t)
    if not token:
        return False
    bagus = [k for k in token if len(k) >= 3]
    return len(bagus) / len(token) >= 0.6


def _kunci(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", t.lower())[:60]


def _interaksi(semua: str) -> dict:
    hasil = {}
    for nama, pola in POLA_INTERAKSI.items():
        m = pola.search(semua)
        hasil[nama] = _ke_angka(m.group(1)) if m else None
    return hasil


def _komentar_dari_blok(blok: list[str], abaikan: set) -> list[str]:
    """Komentar = teks setelah baris nama+@handle."""
    komentar, i = [], 0
    while i < len(blok):
        b = blok[i]
        handle = list(HANDLE.finditer(b))
        if handle:
            sisa = b[handle[-1].end():].strip(" ·-:")
            if len(sisa.split()) >= 3:
                kandidat = sisa
            elif i + 1 < len(blok) and not HANDLE.search(blok[i + 1]):
                kandidat = blok[i + 1]
                i += 1
            else:
                kandidat = ""
            if kandidat and _layak(kandidat) and not any(p.search(kandidat) for p in POLA_INTERAKSI.values()) \
                    and _kunci(kandidat) not in abaikan:
                komentar.append(kandidat)
        i += 1
    return komentar


def baca_layar(gambar: Image.Image) -> dict:
    """Cek cepat: ambil unggahan utama + komentar yang terlihat dari satu screenshot."""
    blok = blok_teks(gambar)
    semua = "\n".join(blok)
    data = {"teks": "", "nama": "", "handle": "", **_interaksi(semua), "komentar": [], "tautan": [], "blok": blok}

    idx_kepala = next((i for i, b in enumerate(blok) if HANDLE.search(b)), None)
    if idx_kepala is None:
        data["teks"] = max(blok, key=len) if blok else ""
        return data
    kepala = blok[idx_kepala]
    m = HANDLE.search(kepala)
    data["handle"] = m.group(0)
    data["nama"] = kepala[:m.start()].strip() or (blok[idx_kepala - 1] if idx_kepala > 0 else "")

    # teks unggahan = blok terpanjang sebelum baris angka interaksi / kepala komentar berikutnya
    batas = len(blok)
    for j in range(idx_kepala + 1, len(blok)):
        if any(p.search(blok[j]) for p in POLA_INTERAKSI.values()) or HANDLE.search(blok[j]):
            batas = j
            break
    calon = [b for b in blok[idx_kepala + 1:batas] if _layak(b)] or [kepala[m.end():]]
    data["teks"] = " ".join(calon).strip()  # unggahan bisa terdiri dari beberapa paragraf
    data["tautan"] = DOMAIN.findall(data["teks"])

    data["komentar"] = _komentar_dari_blok(blok[batas:], {_kunci(data["teks"])})
    return data


def baca_pool(gambar_list: list[Image.Image], teks_utama: str) -> list[str]:
    """Cek mendalam gratis: kumpulkan komentar dari banyak screenshot, buang duplikat."""
    terlihat, hasil = {_kunci(teks_utama)}, []
    for g in gambar_list:
        for k in _komentar_dari_blok(blok_teks(g), terlihat):
            kk = _kunci(k)
            if kk and kk not in terlihat:
                terlihat.add(kk)
                hasil.append(k)
    return hasil
