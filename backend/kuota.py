"""
kuota.py — kuota umum tier Pro: satu kuota = satu cek mendalam Pro, di platform mana pun.

Prototipe: kode langganan dan pemakaian disimpan di kuota.json, direset tiap bulan.
Versi produksi: akun pengguna + basis data + pembayaran.

Variabel lingkungan:
    KUOTA_PRO        -> jumlah cek mendalam Pro per bulan (default 100)
    KODE_PRO_DEMO    -> kode langganan untuk uji/demo (default "demo-pro")
"""

import json
import os
import threading
from datetime import datetime
from pathlib import Path

BERKAS = Path(__file__).with_name("kuota.json")
KUOTA_PRO = int(os.getenv("KUOTA_PRO", "100"))
KODE_VALID = {os.getenv("KODE_PRO_DEMO", "demo-pro")}
_kunci = threading.Lock()


class KuotaError(Exception):
    def __init__(self, status: int, pesan: str):
        super().__init__(pesan)
        self.status = status


def _bulan() -> str:
    return datetime.now().strftime("%Y-%m")


def _muat() -> dict:
    try:
        return json.loads(BERKAS.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def status(kode: str | None) -> dict:
    if not kode or kode not in KODE_VALID:
        raise KuotaError(401, "Kode langganan Pro tidak valid. Isi kode di menu Telisik.")
    catatan = _muat().get(kode, {})
    terpakai = catatan.get("terpakai", 0) if catatan.get("bulan") == _bulan() else 0
    return {"bulan": _bulan(), "batas": KUOTA_PRO, "terpakai": terpakai, "sisa": max(KUOTA_PRO - terpakai, 0)}


def pastikan_ada(kode: str | None) -> dict:
    s = status(kode)
    if s["sisa"] <= 0:
        raise KuotaError(402, f"Kuota Pro bulan ini habis ({s['batas']} cek). Cek cepat dan mode Gratis tetap bisa dipakai.")
    return s


def pakai(kode: str) -> dict:
    """Dipanggil hanya setelah pemeriksaan berhasil, jadi cek yang gagal tidak memotong kuota."""
    with _kunci:
        data = _muat()
        s = status(kode)
        data[kode] = {"bulan": s["bulan"], "terpakai": s["terpakai"] + 1}
        BERKAS.write_text(json.dumps(data, indent=1))
    return status(kode)
