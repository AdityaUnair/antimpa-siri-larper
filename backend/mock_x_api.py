"""
mock_x_api.py — server tiruan X API v2 untuk mencoba tier Pro tanpa token sungguhan.
Format respons mengikuti dokumentasi X API v2. Data fiktif.

    uvicorn mock_x_api:app --port 9000
"""
from fastapi import FastAPI, Request
app = FastAPI()
@app.get("/2/tweets/{tid}")
def tweet(tid: str, request: Request):
    assert request.headers.get("authorization") == "Bearer uji"
    return {"data": {"id": tid, "conversation_id": tid, "text": "ALERTA!!! 18 mahasiswa tewas dibunuh di asrama Kota K. BIADAB!!! BANTU SEBARKAN",
            "public_metrics": {"retweet_count": 360, "quote_count": 15, "reply_count": 12, "like_count": 729}, "entities": {}},
            "includes": {"users": [{"id": "1", "username": "kabarcepat_88", "name": "Kabar Cepat", "created_at": "2026-10-20T00:00:00.000Z",
                                    "public_metrics": {"followers_count": 127}}]}}
@app.get("/2/tweets/search/recent")
def search(query: str, next_token: str | None = None):
    teks = ["@kabarcepat_88 Saya warga Kota K asli, ini hoaks, di sini aman", "@kabarcepat_88 Sumbernya mana?", "@kabarcepat_88 Turut berduka",
            "@kabarcepat_88 wkwk percaya aja", "@kabarcepat_88 Sudah dibantah polda"] * 20
    if next_token is None:
        return {"data": [{"text": t} for t in teks[:100]], "meta": {"next_token": "p2"}}
    return {"data": [{"text": t} for t in teks[:60]], "meta": {}}
