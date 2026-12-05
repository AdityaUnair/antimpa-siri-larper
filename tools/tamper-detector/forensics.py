"""
forensics.py — kumpulan layer deteksi gambar/teks yang ditimpa.

Layer:
1. Metadata   : EXIF (software editor) + jejak C2PA / Content Credentials
2. ELA        : Error Level Analysis (beda tingkat kompresi JPEG)
3. Noise      : inkonsistensi noise residual per blok
4. Reference  : cari gambar mirip di folder reference_db (pHash),
                lalu bandingkan piksel untuk menemukan area yang berubah
"""

import io
from pathlib import Path

import cv2
import imagehash
import numpy as np
from PIL import Image, ExifTags

EDITOR_KEYWORDS = [
    "photoshop", "gimp", "canva", "lightroom", "snapseed", "picsart",
    "firefly", "midjourney", "dall", "stable diffusion", "gemini",
    "magic editor", "pixlr", "affinity", "illustrator", "remini",
]
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


# ---------------------------------------------------------------- utils
def pil_to_bgr(img: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def bgr_to_rgb(arr: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(arr, cv2.COLOR_BGR2RGB)


def heatmap_overlay(base_bgr: np.ndarray, heat: np.ndarray, alpha=0.5) -> np.ndarray:
    """heat: float 0..1 dengan ukuran sama seperti base."""
    heat_u8 = np.clip(heat * 255, 0, 255).astype(np.uint8)
    color = cv2.applyColorMap(heat_u8, cv2.COLORMAP_JET)
    return cv2.addWeighted(base_bgr, 1 - alpha, color, alpha, 0)


def edge_mask(img: Image.Image, dilate: int = 7) -> np.ndarray:
    """True di sekitar tepi tajam (teks, garis). Dipakai supaya
    tepi teks tidak dianggap anomali."""
    gray = cv2.cvtColor(pil_to_bgr(img), cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 60, 150)
    edges = cv2.dilate(edges, np.ones((dilate, dilate), np.uint8))
    return edges > 0


# ------------------------------------------------------- 1. metadata
def check_metadata(raw_bytes: bytes, img: Image.Image) -> dict:
    findings = []
    exif = {}
    try:
        for k, v in (img.getexif() or {}).items():
            tag = ExifTags.TAGS.get(k, str(k))
            exif[tag] = str(v)[:200]
    except Exception:
        pass

    software = exif.get("Software", "")
    if software:
        findings.append(f"Software di EXIF: '{software}'")
        if any(kw in software.lower() for kw in EDITOR_KEYWORDS):
            findings.append("Software termasuk editor/AI tool yang dikenal")

    # C2PA disimpan di box JUMBF; cari penandanya di byte mentah
    low = raw_bytes.lower()
    has_c2pa = b"c2pa" in low or b"jumb" in low
    if has_c2pa:
        findings.append("Ditemukan jejak C2PA / Content Credentials (cek di contentcredentials.org/verify)")

    for kw in EDITOR_KEYWORDS:
        if kw.encode() in low and kw not in software.lower():
            findings.append(f"Kata '{kw}' muncul di metadata/byte file")
            break

    if not exif:
        findings.append("EXIF kosong (wajar untuk screenshot / gambar dari medsos, tapi bisa juga dihapus)")

    # skor: editor terdeteksi = kuat, C2PA = kuat, exif kosong = lemah
    score = 0.0
    if any("editor" in f or "Kata '" in f for f in findings):
        score = max(score, 0.7)
    if has_c2pa:
        score = max(score, 0.6)
    if not exif:
        score = max(score, 0.15)

    return {"score": score, "findings": findings, "exif": exif, "has_c2pa": has_c2pa}


# ------------------------------------------------------------ 2. ELA
def error_level_analysis(img: Image.Image, quality: int = 90) -> dict:
    """Simpan ulang sebagai JPEG, lalu lihat selisihnya.
    Area yang ditempel/diedit sering punya error level berbeda dari sekitarnya."""
    rgb = img.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, "JPEG", quality=quality)
    resaved = Image.open(io.BytesIO(buf.getvalue()))

    a = np.asarray(rgb, dtype=np.float32)
    b = np.asarray(resaved, dtype=np.float32)
    diff = np.abs(a - b).max(axis=2)

    diff = cv2.GaussianBlur(diff, (0, 0), 3)
    norm = diff / (np.percentile(diff, 99.5) + 1e-6)
    norm = np.clip(norm, 0, 1)

    # skor dihitung di area halus saja, karena tepi teks memang selalu "panas"
    smooth = ~edge_mask(rgb)
    vals = diff[smooth] if smooth.mean() > 0.05 else diff.ravel()
    med = np.median(vals) + 1e-6
    hot_ratio = float((vals > med * 4).mean())
    score = float(np.clip(hot_ratio * 8, 0, 1))

    overlay = heatmap_overlay(pil_to_bgr(rgb), norm)
    return {"score": score, "heat": norm, "overlay": bgr_to_rgb(overlay)}


# ---------------------------------------------------------- 3. noise
def noise_inconsistency(img: Image.Image, block: int = 32) -> dict:
    """Ambil residual noise (gambar - median blur), hitung std per blok,
    tandai blok yang noise-nya jauh beda dari median seluruh gambar."""
    gray = cv2.cvtColor(pil_to_bgr(img), cv2.COLOR_BGR2GRAY).astype(np.float32)
    residual = gray - cv2.medianBlur(gray.astype(np.uint8), 3).astype(np.float32)

    smooth = ~edge_mask(img)

    h, w = gray.shape
    rows, cols = max(h // block, 1), max(w // block, 1)
    stds = np.full((rows, cols), np.nan, np.float32)
    for i in range(rows):
        for j in range(cols):
            sl = (slice(i * block, (i + 1) * block), slice(j * block, (j + 1) * block))
            m = smooth[sl]
            if m.mean() > 0.3:  # blok yang mayoritas teks/tepi dilewati
                stds[i, j] = residual[sl][m].std()

    valid = ~np.isnan(stds)
    if valid.sum() < 4:
        return {"score": 0.0, "heat": np.zeros((h, w)), "overlay": bgr_to_rgb(pil_to_bgr(img))}
    # bandingkan dalam skala log: blok dengan noise 2x lebih besar/kecil dari
    # median dianggap janggal (mis. area putih bersih hasil tempelan)
    med = np.median(stds[valid]) + 1e-6
    dev = np.abs(np.log((np.nan_to_num(stds, nan=med) + 1e-3) / med))
    z = dev / np.log(2) * 4  # dev = log(2) -> z = 4
    heat_small = np.clip(z / 6, 0, 1)
    heat = cv2.resize(heat_small, (w, h), interpolation=cv2.INTER_NEAREST)

    # hitung blok yang noise-nya beda >= ~3x dari median
    strong = int((z[valid] >= 6).sum())
    score = float(np.clip(strong / 4, 0, 1))  # 4 blok janggal atau lebih = skor penuh

    overlay = heatmap_overlay(pil_to_bgr(img), heat)
    return {"score": score, "heat": heat, "overlay": bgr_to_rgb(overlay)}


# ------------------------------------------------------ 4. reference
def build_reference_index(folder: str) -> list:
    index = []
    p = Path(folder)
    if not p.exists():
        return index
    for f in sorted(p.iterdir()):
        if f.suffix.lower() in IMG_EXT:
            try:
                im = Image.open(f)
                index.append({"path": str(f), "phash": imagehash.phash(im)})
            except Exception:
                continue
    return index


def find_similar(img: Image.Image, index: list, max_dist: int = 14) -> list:
    """pHash: jarak Hamming kecil = gambar mirip (tahan resize/kompresi)."""
    q = imagehash.phash(img)
    hits = []
    for item in index:
        d = q - item["phash"]
        if d <= max_dist:
            hits.append({"path": item["path"], "distance": int(d)})
    return sorted(hits, key=lambda x: x["distance"])


def align_to_reference(query_bgr: np.ndarray, ref_bgr: np.ndarray) -> np.ndarray:
    """Coba sejajarkan query ke reference pakai ORB + homography.
    Kalau gagal, cukup resize."""
    h, w = ref_bgr.shape[:2]
    try:
        orb = cv2.ORB_create(2000)
        g1 = cv2.cvtColor(query_bgr, cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2GRAY)
        k1, d1 = orb.detectAndCompute(g1, None)
        k2, d2 = orb.detectAndCompute(g2, None)
        if d1 is None or d2 is None:
            raise ValueError
        matches = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
        matches = sorted(matches, key=lambda m: m.distance)[:300]
        if len(matches) < 15:
            raise ValueError
        src = np.float32([k1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
        dst = np.float32([k2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
        H, _ = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
        if H is None:
            raise ValueError
        return cv2.warpPerspective(query_bgr, H, (w, h))
    except Exception:
        return cv2.resize(query_bgr, (w, h))


def compare_with_reference(img: Image.Image, ref_path: str, min_area_ratio=0.0005) -> dict:
    ref_bgr = cv2.imread(ref_path)
    q_bgr = align_to_reference(pil_to_bgr(img), ref_bgr)

    diff = cv2.absdiff(
        cv2.GaussianBlur(q_bgr, (7, 7), 0),
        cv2.GaussianBlur(ref_bgr, (7, 7), 0),
    ).max(axis=2)
    _, mask = cv2.threshold(diff, 45, 255, cv2.THRESH_BINARY)
    # buang bintik-bintik kecil (noise/kompresi), lalu satukan area yang berdekatan
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    mask = cv2.dilate(mask, np.ones((9, 9), np.uint8), iterations=2)

    h, w = mask.shape
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in contours:
        x, y, bw, bh = cv2.boundingRect(c)
        # kotak terlalu besar biasanya tanda alignment gagal, bukan editan
        if min_area_ratio * h * w <= bw * bh <= 0.4 * h * w:
            boxes.append((x, y, bw, bh))

    annotated = q_bgr.copy()
    for (x, y, bw, bh) in boxes:
        cv2.rectangle(annotated, (x, y), (x + bw, y + bh), (0, 0, 255), 3)

    changed_ratio = float((mask > 0).mean())
    score = 0.9 if boxes else 0.0
    return {
        "score": score,
        "boxes": boxes,
        "changed_ratio": changed_ratio,
        "annotated": bgr_to_rgb(annotated),
        "reference": bgr_to_rgb(ref_bgr),
        "mask": mask,
    }


# --------------------------------------------------------- gabungan
def combine_scores(meta: dict, ela: dict, noise: dict, ref: dict | None) -> dict:
    # kalau ada referensi yang cocok, itu bukti paling kuat
    if ref is not None:
        final = 0.6 * ref["score"] + 0.15 * ela["score"] + 0.15 * noise["score"] + 0.1 * meta["score"]
    else:
        final = 0.4 * ela["score"] + 0.4 * noise["score"] + 0.2 * meta["score"]
    final = float(np.clip(final, 0, 1))

    if final >= 0.55:
        label = "Kemungkinan besar DIEDIT"
    elif final >= 0.3:
        label = "MENCURIGAKAN — perlu dicek manual"
    else:
        label = "Tidak ada indikasi kuat editan"
    return {"score": final, "label": label}
