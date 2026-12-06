"""
main.py — backend Telisik (FastAPI), dua tier.

    Gratis : POST /analyze/gratis  -> screenshot dari pengguna (cek cepat) + pool screenshot (cek mendalam), dibaca dengan OCR
    Pro    : POST /analyze/pro     -> cek mendalam dengan kuota umum (berlaku di semua platform).
                                      Sumber data dipilih otomatis: API resmi bila platform punya
                                      konektor (sekarang X), selain itu pool screenshot hingga 30.
             GET  /kuota           -> sisa kuota Pro (header X-Telisik-Key)
    Umum   : POST /analyze         -> data yang sudah terstruktur (dipakai internal dan untuk pengujian)

Jalankan:
    uvicorn main:app --reload --port 8000

Variabel lingkungan opsional:
    X_BEARER_TOKEN     -> mengaktifkan konektor X API v2 untuk tier Pro
    KUOTA_PRO          -> kuota cek mendalam Pro per bulan (default 100), lihat kuota.py
    FACTCHECK_API_KEY  -> Google Fact Check Tools API
    SERPAPI_KEY        -> penelusuran gambar terbalik (Google Lens via SerpAPI), dipakai tier Pro
"""

import asyncio
import os
import re
import time

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import kuota
from ocr import baca_layar, baca_pool, dari_data_url
from scoring import (
    AKUN_SATIRE, NAMA_SINYAL, gabungkan, sinyal_akun, sinyal_dari_eksternal,
    sinyal_komentar, sinyal_konten, sinyal_penyebaran, sinyal_sumber,
)
from xapi import XApiError, ambil_unggahan as ambil_x

# Konektor tier Pro per platform. Platform tanpa konektor tetap bisa diperiksa lewat tier Gratis.
KONEKTOR_PRO = {"x": ambil_x}


def platform_dari_url(url: str) -> str | None:
    host = re.sub(r"^https?://(www\.|mobile\.)?", "", url or "").split("/")[0].lower()
    if host in ("x.com", "twitter.com") or re.search(r"/status/\d+", url or ""):
        return "x"
    for nama in ("threads", "instagram", "facebook", "tiktok", "youtube"):
        if nama in host:
            return nama
    return None

FACTCHECK_API_KEY = os.getenv("FACTCHECK_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
BATAS_POOL = {"gratis": 10, "pro": 30}

app = FastAPI(title="Telisik API", version="0.2")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Unggahan(BaseModel):
    mode: str = "cepat"
    url: str = ""
    teks: str = ""
    handle: str = ""
    nama: str = ""
    pengikut: int | None = None
    tanggal_dibuat: str | None = None
    suka: int | None = None
    dibagikan: int | None = None
    jumlah_komentar: int | None = None
    komentar: list[str] = []
    tautan: list[str] = []
    gambar: list[str] = []


class PermintaanGratis(BaseModel):
    mode: str = "cepat"          # "cepat" = satu screenshot layar; "mendalam" = + pool screenshot
    url: str = ""
    layar: str                   # data URL PNG/JPEG dari screenshot layar
    pool: list[str] = []         # screenshot komentar yang ditambahkan pengguna satu per satu


class PermintaanPro(BaseModel):
    url: str
    layar: str | None = None     # dipakai bila platform belum punya konektor API
    pool: list[str] = []


# ------------------------------------------------------ verifikasi eksternal
async def cek_fakta(teks: str) -> dict | None:
    if not FACTCHECK_API_KEY or not teks.strip():
        return None
    kalimat = [k.strip() for k in re.split(r"[.!?\n]", teks) if len(k.strip()) > 20]
    query = (kalimat[0] if kalimat else teks)[:120]
    try:
        async with httpx.AsyncClient(timeout=6) as client:
            r = await client.get(
                "https://factchecktools.googleapis.com/v1alpha1/claims:search",
                params={"query": query, "languageCode": "id", "key": FACTCHECK_API_KEY},
            )
            data = r.json()
    except Exception as e:
        return {"skor": None, "alasan": f"Cek fakta gagal: {e}", "detail": {}}
    klaim = data.get("claims", [])
    if not klaim:
        return {"skor": 0.3, "alasan": "Belum ada artikel cek fakta yang cocok", "detail": {"query": query}}
    ulasan = klaim[0].get("claimReview", [{}])[0]
    rating = (ulasan.get("textualRating") or "").lower()
    palsu = any(k in rating for k in ["salah", "hoaks", "hoax", "keliru", "false", "palsu", "menyesatkan"])
    return {
        "skor": 0.95 if palsu else 0.2,
        "alasan": f"Cek fakta {ulasan.get('publisher', {}).get('name', '')}: {ulasan.get('textualRating', '')}",
        "detail": {"url": ulasan.get("url"), "query": query},
    }


async def jejak_gambar(url_gambar: str) -> dict | None:
    """Cari gambar serupa. Yang dinilai bukan jumlah salinan, tetapi apakah
    sumber terdekatnya akun satire/meme atau berita tahun-tahun sebelumnya."""
    if not SERPAPI_KEY or not url_gambar:
        return None
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get("https://serpapi.com/search.json",
                                 params={"engine": "google_lens", "url": url_gambar, "api_key": SERPAPI_KEY})
            data = r.json()
    except Exception as e:
        return {"skor": None, "alasan": f"Pencarian gambar gagal: {e}", "detail": {}}
    cocok = data.get("visual_matches", [])
    satire = [m for m in cocok
              if any(k in (m.get("source", "") + m.get("title", "")).lower() for k in AKUN_SATIRE)]
    tahun_lama = [m for m in cocok if re.search(r"\b20(0\d|1\d|2[0-4])\b", m.get("title", ""))]
    if satire:
        return {"skor": 0.8, "alasan": "Gambar serupa ditemukan di sumber satire/meme",
                "detail": {"contoh": satire[0].get("link")}}
    if tahun_lama:
        return {"skor": 0.7, "alasan": "Gambar serupa sudah beredar di berita tahun-tahun sebelumnya",
                "detail": {"contoh": tahun_lama[0].get("link")}}
    return {"skor": 0.2 if cocok else 0.4,
            "alasan": "Gambar serupa ditemukan tanpa tanda daur ulang" if cocok else "Gambar serupa tidak ditemukan",
            "detail": {"jumlah_cocok": len(cocok)}}


# --------------------------------------------------------------- penilaian
async def nilai(u: Unggahan, telusuri_gambar: bool = False) -> dict:
    t0 = time.time()
    tugas = [cek_fakta(u.teks)]
    if telusuri_gambar and u.gambar:
        tugas.append(jejak_gambar(u.gambar[0]))
    hasil_eks = await asyncio.gather(*tugas)  # berjalan paralel
    hasil_gambar = hasil_eks[1] if len(hasil_eks) > 1 else None

    sinyal = {
        "konten": sinyal_konten(u.teks),
        "sumber": sinyal_sumber(u.handle, u.nama, u.tautan),
        "akun": sinyal_akun(u.pengikut, u.tanggal_dibuat),
        "penyebaran": sinyal_penyebaran(u.pengikut, u.dibagikan, u.jumlah_komentar, u.suka),
        "komentar": sinyal_komentar(u.komentar),
        "gambar": sinyal_dari_eksternal(hasil_gambar, "Penelusuran gambar"),
        "verifikasi": sinyal_dari_eksternal(hasil_eks[0], "Cek fakta"),
    }
    hasil = gabungkan(sinyal)
    hasil["mode"] = u.mode
    hasil["waktu_detik"] = round(time.time() - t0, 2)
    hasil["jumlah_komentar_dibaca"] = len(u.komentar)
    hasil["sinyal"] = [
        {"kunci": k, "nama": NAMA_SINYAL[k], "skor": v["skor"], "alasan": v["alasan"]}
        for k, v in sinyal.items()
    ]
    return hasil


# ----------------------------------------------------------------- endpoint
@app.get("/")
def cek_server():
    return {"status": "ok", "konektor_api": list(KONEKTOR_PRO) if os.getenv("X_BEARER_TOKEN") else [],
            "factcheck": bool(FACTCHECK_API_KEY), "gambar": bool(SERPAPI_KEY)}


@app.post("/analyze")
async def analyze(u: Unggahan):
    return await nilai(u, telusuri_gambar=u.mode == "mendalam")


async def nilai_screenshot(tier: str, mode: str, url: str, layar_b64: str, pool_b64: list[str]) -> dict:
    """Jalur screenshot (OCR), dipakai tier Gratis dan tier Pro di platform tanpa konektor API."""
    t0 = time.time()
    if len(pool_b64) > BATAS_POOL[tier]:
        raise HTTPException(400, f"Pool maksimal {BATAS_POOL[tier]} screenshot.")
    try:
        layar = await asyncio.to_thread(baca_layar, dari_data_url(layar_b64))
        komentar = list(layar["komentar"])
        if mode == "mendalam" and pool_b64:
            gambar_pool = [dari_data_url(s) for s in pool_b64]
            tambahan = await asyncio.to_thread(baca_pool, gambar_pool, layar["teks"])
            komentar += [k for k in tambahan if k not in komentar]
    except Exception as e:
        raise HTTPException(422, f"Screenshot tidak bisa dibaca: {e}")
    if not layar["teks"]:
        raise HTTPException(422, "Teks unggahan tidak terbaca dari screenshot.")

    u = Unggahan(mode=mode, url=url, teks=layar["teks"], handle=layar["handle"], nama=layar["nama"],
                 suka=layar["suka"], dibagikan=layar["dibagikan"], jumlah_komentar=layar["jumlah_komentar"],
                 komentar=komentar, tautan=layar.get("tautan", []))
    hasil = await nilai(u)
    hasil.update({"tier": tier, "sumber_data": "screenshot",
                  "jumlah_screenshot": 1 + (len(pool_b64) if mode == "mendalam" else 0),
                  "teks_terbaca": layar["teks"], "waktu_detik": round(time.time() - t0, 2)})
    return hasil


@app.post("/analyze/gratis")
async def analyze_gratis(p: PermintaanGratis):
    return await nilai_screenshot("gratis", p.mode, p.url, p.layar, p.pool)


@app.get("/kuota")
def cek_kuota(x_telisik_key: str | None = Header(default=None)):
    try:
        return kuota.status(x_telisik_key)
    except kuota.KuotaError as e:
        raise HTTPException(e.status, str(e))


@app.post("/analyze/pro")
async def analyze_pro(p: PermintaanPro, x_telisik_key: str | None = Header(default=None)):
    """Cek mendalam Pro: 1 kuota, platform apa pun. Sumber data dipilih otomatis."""
    t0 = time.time()
    try:
        kuota.pastikan_ada(x_telisik_key)
    except kuota.KuotaError as e:
        raise HTTPException(e.status, str(e))

    platform = platform_dari_url(p.url)
    if platform in KONEKTOR_PRO and os.getenv("X_BEARER_TOKEN"):
        try:
            data = await KONEKTOR_PRO[platform](p.url)
        except XApiError as e:
            raise HTTPException(400, str(e))
        hasil = await nilai(Unggahan(mode="mendalam", **data), telusuri_gambar=True)
        hasil.update({"sumber_data": "api"})
    elif p.layar:
        hasil = await nilai_screenshot("pro", "mendalam", p.url, p.layar, p.pool)
    else:
        raise HTTPException(400, "Platform ini belum punya konektor API. Kirim screenshot unggahan dan komentar.")

    sisa = kuota.pakai(x_telisik_key)  # hanya dipotong bila pemeriksaan berhasil
    hasil.update({"tier": "pro", "mode": "mendalam", "platform": platform, "kuota": sisa,
                  "waktu_detik": round(time.time() - t0, 2)})
    return hasil
