"""
scoring.py — menghitung Indeks Risiko Hoaks dari 7 kelompok sinyal.

Versi MVP: sinyal dihitung dengan aturan dan leksikon (bukan model terlatih),
sesuai roadmap tahap 1 di proposal. Nanti tiap fungsi sinyal bisa diganti
model (IndoBERT, LightGBM) tanpa mengubah struktur keluaran.

Setiap sinyal mengembalikan:
    {"skor": 0..1 atau None, "alasan": str, "detail": dict}
None = sinyal tidak tersedia (mis. data pengikut tidak terbaca).
"""

import re
from datetime import date

# ------------------------------------------------------------------ leksikon
KATA_PROVOKATIF = [
    "biadab", "bantai", "dibantai", "dibunuh", "dibakar", "chaos", "darurat",
    "alerta", "siaga", "kafir", "antek", "penjajah", "lawan", "serbu", "bakar",
    "usir", "habisi", "tumpas", "genosida", "pembantaian",
]
AJAKAN_SEBAR = [
    "bantu sebarkan", "sebarkan", "viralkan", "share", "bagikan", "biar semua orang",
    "sebelum dihapus", "jangan sampai tenggelam", "up terus",
]
POLA_KORBAN = re.compile(
    r"\b\d{1,4}\s*(orang|mahasiswa|warga|korban|jiwa|anak|santri|siswa)\b[^.!?\n]{0,40}"
    r"\b(tewas|meninggal|dibunuh|terbunuh|mati|gugur|hilang|diperkosa)\b",
    re.IGNORECASE,
)
PENANDA_SUMBER = ["menurut", "dikutip", "sumber:", "dilansir", "kata kapolda", "kata polisi",
                  "siaran pers", "keterangan resmi"]

MEDIA_TERVERIFIKASI = [  # contoh daftar; versi produksi memakai data Dewan Pers
    "kompascom", "detikcom", "tempodotco", "cnnindonesia", "antaranews", "kumparan",
    "liputan6dotcom", "tvrinews", "republikaonline", "jawapos", "tribunnews",
    "metro_tv", "beritasatu", "idntimes", "narasinewsroom", "kemkomdigi", "divhumas_polri",
    "harian_nusantara",  # akun media fiktif untuk halaman demo
]
DOMAIN_MEDIA = [
    "kompas.com", "detik.com", "tempo.co", "cnnindonesia.com", "antaranews.com",
    "kumparan.com", "liputan6.com", "tvrinews.com", "republika.co.id", "jawapos.com",
    "tribunnews.com", "beritasatu.com", "idntimes.com", "komdigi.go.id", "polri.go.id",
    "turnbackhoax.id", "cekfakta.com",
]
AKUN_SATIRE = [  # contoh; dikurasi manual di versi produksi
    "satire", "meme", "parodi", "hiburan", "receh", "fiksi", "lelucon",
]

KOMENTAR_BANTAH = [
    "hoaks", "hoax", "tidak benar", "gak benar", "nggak benar", "ga bener", "fitnah",
    "sumbernya mana", "sumber?", "mana sumbernya", "provokasi", "jangan percaya",
    "berita lama", "editan", "diedit", "sudah dibantah", "sudah klarifikasi", "jangan giring opini",
    "menggiring opini", "aman kok", "kondusif",
]
KOMENTAR_SAKSI = [
    "saya warga", "sy warga", "aku warga", "saya di lokasi", "saya tinggal di",
    "warga asli", "orang sini", "saya lagi di", "dekat rumah saya", "di sini aman",
    "disini aman",
]
KOMENTAR_IRONI = [
    "wkwk", "awokawok", "haha", "hahaha", "\U0001F923", "\U0001F602", "/s", "canda",
    "bercanda", "becanda", "lol", "percaya aja", "kocak", "ngakak", "mantap pak",
    "pinter banget", "plis deh",
]
KOMENTAR_DUKUNG = [
    "turut berduka", "biadab", "usut tuntas", "innalillahi", "ya allah", "sebarkan",
    "tangkap pelakunya", "kurang ajar", "keadilan", "lawan",
]


def _ada(teks: str, daftar: list) -> list:
    t = teks.lower()
    return [k for k in daftar if k in t]


def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


# ------------------------------------------------------------- 1. konten
def sinyal_konten(teks: str) -> dict:
    if not teks.strip():
        return {"skor": None, "alasan": "Teks unggahan tidak terbaca", "detail": {}}
    huruf = [c for c in teks if c.isalpha()]
    rasio_kapital = sum(c.isupper() for c in huruf) / max(len(huruf), 1)
    provokatif = _ada(teks, KATA_PROVOKATIF)
    ajakan = _ada(teks, AJAKAN_SEBAR)
    korban = POLA_KORBAN.search(teks)
    ada_sumber = bool(_ada(teks, PENANDA_SUMBER))
    seru = teks.count("!")

    skor = 0.0
    alasan = []
    if korban and not ada_sumber:
        skor += 0.35
        alasan.append("menyebut angka korban tanpa sumber")
    if provokatif:
        skor += min(0.25, 0.08 * len(provokatif))
        alasan.append("bahasa provokatif")
    if ajakan:
        skor += 0.2
        alasan.append("ajakan menyebarkan")
    if rasio_kapital > 0.4 and len(huruf) > 30:
        skor += 0.15
        alasan.append("banyak huruf kapital")
    if seru >= 3:
        skor += 0.05
    return {
        "skor": _clip(skor),
        "alasan": ("Isi: " + ", ".join(alasan)) if alasan else "Isi tidak menunjukkan pola provokatif",
        "detail": {"kata_provokatif": provokatif, "ajakan": ajakan,
                   "klaim_korban": korban.group(0) if korban else None,
                   "rasio_kapital": round(rasio_kapital, 2)},
    }


# -------------------------------------------------------------- 2. sumber
def sinyal_sumber(handle: str, nama: str, tautan: list) -> dict:
    h = (handle or "").lower().lstrip("@")
    n = (nama or "").lower()
    # OCR sering menghilangkan "_" atau memotong handle, jadi bandingkan versi tanpa simbol
    hn = re.sub(r"[^a-z0-9]", "", h)
    cocok = lambda m: m == h or (len(hn) >= 6 and re.sub(r"[^a-z0-9]", "", m).startswith(hn))
    if any(cocok(m) for m in MEDIA_TERVERIFIKASI):
        return {"skor": 0.05, "alasan": "Diunggah akun media terverifikasi", "detail": {"jenis": "media"}}
    if any(k in h or k in n for k in AKUN_SATIRE):
        return {"skor": 0.5, "alasan": "Akun bercirikan satire/meme, bukan sumber berita",
                "detail": {"jenis": "satire"}}
    tautan_media = [u for u in (tautan or []) if any(d in u for d in DOMAIN_MEDIA)]
    if tautan_media:
        return {"skor": 0.2, "alasan": "Akun pribadi, tetapi menautkan media terverifikasi",
                "detail": {"jenis": "pribadi+tautan", "tautan": tautan_media}}
    return {"skor": 0.7, "alasan": "Akun pribadi tanpa tautan ke sumber resmi",
            "detail": {"jenis": "pribadi"}}


# ----------------------------------------------------------- 3. profil akun
def sinyal_akun(pengikut, tanggal_dibuat) -> dict:
    if pengikut is None and not tanggal_dibuat:
        return {"skor": None, "alasan": "Profil akun tidak terbaca", "detail": {}}
    skor, alasan, umur_hari = 0.0, [], None
    if tanggal_dibuat:
        try:
            umur_hari = (date.today() - date.fromisoformat(tanggal_dibuat[:10])).days
            if umur_hari < 90:
                skor += 0.5
                alasan.append(f"akun baru ({umur_hari} hari)")
            elif umur_hari < 365:
                skor += 0.2
        except ValueError:
            pass
    if pengikut is not None and pengikut < 500:
        skor += 0.3
        alasan.append(f"pengikut sedikit ({pengikut})")
    return {"skor": _clip(skor),
            "alasan": ("Akun: " + ", ".join(alasan)) if alasan else "Profil akun wajar",
            "detail": {"pengikut": pengikut, "umur_hari": umur_hari}}


# -------------------------------------------------------- 4. pola penyebaran
def sinyal_penyebaran(pengikut, dibagikan, komentar, suka) -> dict:
    if dibagikan is None:
        return {"skor": None, "alasan": "Angka interaksi tidak terbaca", "detail": {}}
    skor, alasan = 0.0, []
    if pengikut:
        r = dibagikan / max(pengikut, 1)
        if r >= 1:
            skor += 0.6
            alasan.append(f"dibagikan {dibagikan}x dari akun berpengikut {pengikut}")
        elif r >= 0.3:
            skor += 0.3
    if komentar is not None:
        r2 = dibagikan / max(komentar, 1)
        if r2 >= 10 and dibagikan >= 50:
            skor += 0.4
            alasan.append(f"banyak dibagikan ({dibagikan}) tapi sedikit diskusi ({komentar} komentar)")
    return {"skor": _clip(skor),
            "alasan": ("Penyebaran: " + "; ".join(alasan)) if alasan else "Pola penyebaran wajar",
            "detail": {"dibagikan": dibagikan, "komentar": komentar, "suka": suka, "pengikut": pengikut}}


# ------------------------------------------------------- 5. respons komentar
def klasifikasi_komentar(teks: str) -> str:
    """Urutan penting: ironi dicek dulu agar komentar bercanda tidak dihitung dukungan."""
    if _ada(teks, KOMENTAR_IRONI):
        return "ironi"
    if _ada(teks, KOMENTAR_SAKSI) and _ada(teks, KOMENTAR_BANTAH + ["aman", "tidak ada"]):
        return "saksi_bantah"
    if _ada(teks, KOMENTAR_BANTAH):
        return "bantah"
    if _ada(teks, KOMENTAR_DUKUNG):
        return "dukung"
    return "netral"


def sinyal_komentar(daftar_komentar: list) -> dict:
    if not daftar_komentar:
        return {"skor": None, "alasan": "Belum ada komentar yang terbaca", "detail": {}}
    label = [klasifikasi_komentar(k) for k in daftar_komentar]
    n = len(label)
    hit = {l: label.count(l) for l in ["saksi_bantah", "bantah", "dukung", "ironi", "netral"]}
    p_bantah = (hit["bantah"] + hit["saksi_bantah"]) / n
    p_ironi = hit["ironi"] / n
    skor = 0.0
    alasan = []
    if hit["saksi_bantah"]:
        skor += 0.5
        alasan.append(f"{hit['saksi_bantah']} komentar dari pengguna yang mengaku warga lokasi membantah")
    if p_bantah >= 0.2:
        skor += 0.3
        alasan.append(f"{round(p_bantah*100)}% komentar meragukan atau membantah")
    if p_ironi >= 0.3:
        skor += 0.2
        alasan.append(f"{round(p_ironi*100)}% komentar bernada bercanda/ironi")
    return {"skor": _clip(skor),
            "alasan": ("Komentar: " + "; ".join(alasan)) if alasan else "Komentar tidak menunjukkan bantahan",
            "detail": {"jumlah": n, **hit,
                       "contoh_bantahan": [k for k, l in zip(daftar_komentar, label)
                                           if l in ("saksi_bantah", "bantah")][:3]}}


# ------------------------------------------------- 6 & 7. sinyal eksternal
def sinyal_dari_eksternal(hasil: dict | None, nama: str) -> dict:
    if not hasil:
        return {"skor": None, "alasan": f"{nama} tidak dijalankan", "detail": {}}
    return hasil


# ------------------------------------------------------------- penggabungan
BOBOT = {
    "konten": 1.0, "sumber": 0.8, "akun": 0.6, "penyebaran": 1.0,
    "komentar": 1.2, "gambar": 1.0, "verifikasi": 1.5,
}
NAMA_SINYAL = {
    "konten": "Konten", "sumber": "Sumber", "akun": "Profil akun", "penyebaran": "Penyebaran",
    "komentar": "Komentar", "gambar": "Jejak gambar", "verifikasi": "Verifikasi",
}


def gabungkan(sinyal: dict) -> dict:
    tersedia = {k: v for k, v in sinyal.items() if v["skor"] is not None}
    if not tersedia:
        return {"skor": 0.0, "tingkat": "tidak diketahui", "keyakinan": 0.0, "alasan": []}
    total_bobot = sum(BOBOT[k] for k in tersedia)
    skor = sum(BOBOT[k] * v["skor"] for k, v in tersedia.items()) / total_bobot

    # bukti kuat menaikkan skor minimum (mirip aturan pakar)
    if tersedia.get("verifikasi", {}).get("skor", 0) >= 0.9:
        skor = max(skor, 0.85)
    if tersedia.get("komentar", {}).get("detail", {}).get("saksi_bantah"):
        skor = max(skor, 0.6)

    tingkat = "tinggi" if skor >= 0.55 else "sedang" if skor >= 0.3 else "rendah"
    kontribusi = sorted(tersedia.items(), key=lambda kv: BOBOT[kv[0]] * kv[1]["skor"], reverse=True)
    if tingkat == "rendah":
        # risiko rendah: tampilkan sinyal yang paling menenangkan
        urutan = ["verifikasi", "sumber", "komentar", "penyebaran", "konten", "gambar", "akun"]
        alasan = [tersedia[k]["alasan"] for k in urutan if k in tersedia and tersedia[k]["skor"] <= 0.2][:3]
    else:
        alasan = [v["alasan"] for k, v in kontribusi if v["skor"] >= 0.3][:3]
    if not alasan:
        alasan = ["Tidak ditemukan tanda risiko yang menonjol"]
    return {
        "skor": round(skor, 2),
        "tingkat": tingkat,
        "keyakinan": round(len(tersedia) / len(BOBOT), 2),
        "alasan": alasan,
    }
