"""
xapi.py — tier Pro: mengambil data unggahan lewat X API v2 resmi.

Kebutuhan: X_BEARER_TOKEN (Developer Console X, paket pay-per-use).
Biaya (Des 2026): baca post $0.005/post, baca user $0.010/user. Satu pemeriksaan
dengan 200 balasan sekitar $1, jadi mode ini untuk paket berbayar/institusi.

Catatan: pencarian balasan memakai recent search (7 hari terakhir), cocok untuk
deteksi dini unggahan yang baru beredar.
"""

import os
import re

import httpx

X_API_BASE = os.getenv("X_API_BASE", "https://api.x.com/2")


class XApiError(Exception):
    pass


def id_dari_url(url: str) -> str | None:
    m = re.search(r"/status/(\d+)", url or "")
    return m.group(1) if m else None


async def ambil_unggahan(url: str, batas_balasan: int = 200) -> dict:
    token = os.getenv("X_BEARER_TOKEN")
    if not token:
        raise XApiError("Mode Pro membutuhkan X_BEARER_TOKEN di server.")
    tweet_id = id_dari_url(url)
    if not tweet_id:
        raise XApiError("Buka halaman satu unggahan (URL berisi /status/...).")

    h = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(base_url=X_API_BASE, headers=h, timeout=15) as c:
        r = await c.get(f"/tweets/{tweet_id}", params={
            "tweet.fields": "public_metrics,created_at,conversation_id,entities",
            "expansions": "author_id,attachments.media_keys",
            "user.fields": "public_metrics,created_at,username,name",
            "media.fields": "url,preview_image_url",
        })
        if r.status_code != 200:
            raise XApiError(f"X API menolak permintaan ({r.status_code}).")
        j = r.json()
        t = j["data"]
        user = (j.get("includes", {}).get("users") or [{}])[0]
        media = j.get("includes", {}).get("media") or []
        pm = t.get("public_metrics", {})

        # balasan dalam percakapan yang sama, maksimal batas_balasan
        balasan, token_berikut = [], None
        while len(balasan) < batas_balasan:
            params = {"query": f"conversation_id:{t.get('conversation_id', tweet_id)} is:reply",
                      "max_results": 100, "tweet.fields": "text"}
            if token_berikut:
                params["next_token"] = token_berikut
            rs = await c.get("/tweets/search/recent", params=params)
            if rs.status_code != 200:
                break
            js = rs.json()
            balasan += [b["text"] for b in js.get("data", [])]
            token_berikut = js.get("meta", {}).get("next_token")
            if not token_berikut:
                break

    # buang mention di awal balasan ("@akun teks...")
    bersih = [re.sub(r"^(@\w+\s+)+", "", b).strip() for b in balasan[:batas_balasan]]
    return {
        "url": url,
        "teks": t.get("text", ""),
        "handle": "@" + user.get("username", ""),
        "nama": user.get("name", ""),
        "pengikut": user.get("public_metrics", {}).get("followers_count"),
        "tanggal_dibuat": (user.get("created_at") or "")[:10] or None,
        "suka": pm.get("like_count"),
        "dibagikan": (pm.get("retweet_count") or 0) + (pm.get("quote_count") or 0),
        "jumlah_komentar": pm.get("reply_count"),
        "komentar": [b for b in bersih if b],
        "tautan": [u.get("expanded_url", "") for u in t.get("entities", {}).get("urls", [])],
        "gambar": [m.get("url") or m.get("preview_image_url") for m in media if m.get("url") or m.get("preview_image_url")],
    }
