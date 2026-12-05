"""
main.py — backend Telisik (FastAPI).

Jalankan:
    uvicorn main:app --reload --port 8000

Variabel lingkungan opsional (kalau tidak diisi, sinyal terkait dilewati):
    FACTCHECK_API_KEY  -> Google Fact Check Tools API (gratis, butuh API key Google Cloud)
    SERPAPI_KEY        -> pencarian gambar terbalik via SerpAPI (Google Lens), dipakai di mode mendalam
"""

import asyncio
import os
import re
import time

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from scoring import (
    AKUN_SATIRE, NAMA_SINYAL, gabungkan, sinyal_akun, sinyal_dari_eksternal,
    sinyal_komentar, sinyal_konten, sinyal_penyebaran, sinyal_sumber,
)

FACTCHECK_API_KEY = os.getenv("FACTCHECK_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")

app = FastAPI(title="Telisik API", version="0.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Unggahan(BaseModel):
    mode: str = "cepat"              # "cepat" atau "mendalam"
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


# ------------------------------------------------------ verifikasi eksternal
async def cek_fakta(teks: str) -> dict | None:
    if not FACTCHECK_API_KEY or not teks.strip():
        return None
    # ambil kalimat pertama yang cukup panjang sebagai kueri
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
    """Mode mendalam: cari gambar serupa. Yang dinilai bukan jumlah salinan,
    tetapi apakah sumber pertama/terdekatnya akun satire/meme atau berita lama."""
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


# ----------------------------------------------------------------- endpoint
@app.get("/")
def cek_server():
    return {"status": "ok", "factcheck": bool(FACTCHECK_API_KEY), "gambar": bool(SERPAPI_KEY)}


@app.post("/analyze")
async def analyze(u: Unggahan):
    t0 = time.time()
    tugas_eksternal = [cek_fakta(u.teks)]
    if u.mode == "mendalam" and u.gambar:
        tugas_eksternal.append(jejak_gambar(u.gambar[0]))
    hasil_eks = await asyncio.gather(*tugas_eksternal)  # berjalan paralel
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
    hasil["sinyal"] = [
        {"kunci": k, "nama": NAMA_SINYAL[k], "skor": v["skor"], "alasan": v["alasan"]}
        for k, v in sinyal.items()
    ]
    return hasil
