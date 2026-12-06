# Telisik — Deteksi Dini Hoaks dalam Satu Pintasan

Ekstensi peramban yang menilai **risiko hoaks** sebuah unggahan media sosial dalam satu pintasan (**Alt + Shift + T**). Telisik menilai isi unggahan, sumber, pola penyebaran, dan komentar, lalu menampilkan notifikasi tingkat risiko (rendah / sedang / tinggi) beserta tiga alasan utamanya. Penilaian risiko, bukan vonis: keputusan tetap di tangan pengguna.

Ada dua tier:

| Tier | Cara mendapatkan data | Cek cepat | Cek mendalam |
| --- | --- | --- | --- |
| **Gratis** (semua platform) | Screenshot layar yang diambil atas tindakan pengguna, dibaca dengan OCR (Tesseract). Ekstensi **tidak membaca isi halaman dan tidak menggulir otomatis**. | 1 screenshot layar | Pengguna menggulir sendiri ke komentar dan menambah screenshot satu per satu ke *pool* (maks. 10), lalu menekan **Analisis** |
| **Pro** (per platform) | API resmi platform. Konektor yang sudah ada: **X API v2** (butuh `X_BEARER_TOKEN`). Di platform tanpa konektor, Telisik otomatis memakai jalur Gratis | Unggahan + profil akun + hingga 200 balasan | Sama, ditambah penelusuran gambar |

Pemisahan ini dibuat karena platform seperti X melarang *scraping* dan otomatisasi peramban di luar API resmi. Jalur screenshot tidak bergantung pada struktur halaman, jadi bisa dipakai di X, Threads, Instagram, Facebook, TikTok, YouTube, maupun screenshot grup WhatsApp.

Proyek ini disiapkan untuk **Hackvidia, Arkavidia 11.0 ITB** oleh Tim SIRI LARPER:
Aulia Rachmat Aditya · Yesa Giventta Putra · Greg Ezra Sebastian Sitorus · Joeang Ikhsan Putra.

Latar belakang, riwayat keputusan, status implementasi, dan pekerjaan yang tersisa ada di [`CONTEXT.md`](CONTEXT.md).

## Isi repositori

| Folder | Isi |
| --- | --- |
| `laporan/` | Proposal (`.docx` dan `.pdf`), Lean Canvas (`.png` dan `.pdf`), daftar pertanyaan survei |
| `backend/` | API FastAPI: `scoring.py` (7 kelompok sinyal), `ocr.py` (tier Gratis), `xapi.py` (tier Pro), `mock_x_api.py` (X API tiruan untuk uji) |
| `extension/` | Ekstensi Chrome (Manifest V3): pintasan, screenshot, pool screenshot, pilihan tier, notifikasi |
| `demo/` | Dua halaman uji yang meniru struktur unggahan X (konten fiktif) |
| `demo-online/` | Versi demo satu file yang berjalan tanpa backend dan tanpa ekstensi |
| `tools/tamper-detector/` | Prototipe deteksi gambar yang ditimpa (ELA, noise, perbandingan dengan referensi), sinyal pendukung |

## Cara tercepat melihat demo (tanpa instal apa pun)

Buka `demo-online/index.html` di Chrome (klik dua kali file-nya). Pilih unggahan, lalu tekan **Alt + Shift + T** atau klik **Jalankan Telisik**. Skor dihitung di halaman itu dengan aturan yang sama dengan backend.

## Menjalankan prototipe lengkap (backend + ekstensi)

Kebutuhan: Python 3.10 atau lebih baru, Google Chrome, dan **Tesseract OCR** dengan bahasa Indonesia (untuk tier Gratis).

### 0. Instal Tesseract

- macOS: `brew install tesseract tesseract-lang`
- Ubuntu/Debian: `sudo apt install tesseract-ocr tesseract-ocr-ind`
- Windows: pasang dari https://github.com/UB-Mannheim/tesseract/wiki, centang bahasa **Indonesian** saat instalasi, lalu tambahkan folder instalasinya (mis. `C:\Program Files\Tesseract-OCR`) ke PATH.

Cek: `tesseract --list-langs` harus memuat `ind`.

### 1. Backend

macOS / Linux:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Windows (PowerShell):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Cek di peramban: `http://localhost:8000` harus menampilkan `{"status":"ok", ...}`.

### 2. Halaman demo (terminal kedua)

```bash
cd demo
python3 -m http.server 8080      # Windows: python -m http.server 8080
```

### 3. Pasang ekstensi

1. Buka `chrome://extensions` dan nyalakan **Developer mode** (kanan atas).
2. Klik **Load unpacked**, pilih folder `extension/`.
3. Klik ikon Telisik, pilih mode **Gratis**.
4. Buka `http://localhost:8080/hoaks.html`, lalu tekan **Alt + Shift + T** (cek cepat dari screenshot layar).
5. Klik **Cek mendalam** di notifikasi. Gulir ke komentar, tekan **Tambah screenshot** (atau **Alt + Shift + S**) beberapa kali, lalu **Analisis**.
6. Coba juga `http://localhost:8080/berita.html` sebagai pembanding (risiko rendah).

Jika pintasan tidak bekerja, atur ulang di `chrome://extensions/shortcuts`.

### 4. Mencoba tier Pro tanpa token X (server tiruan)

```bash
cd backend
uvicorn mock_x_api:app --port 9000          # terminal ketiga
X_BEARER_TOKEN=uji X_API_BASE=http://localhost:9000/2 uvicorn main:app --port 8000
```

Di ekstensi pilih mode **Pro**, buka `http://localhost:8080/hoaks.html#/status/1234567890`, lalu tekan **Alt + Shift + T**. Dengan token sungguhan, cukup isi `X_BEARER_TOKEN` dan buka unggahan asli di x.com.

Windows PowerShell: `$env:X_BEARER_TOKEN="uji"; $env:X_API_BASE="http://localhost:9000/2"`.

### Sinyal opsional (butuh API key)

Tanpa kunci ini, demo tetap berjalan (4–5 dari 7 sinyal).

```bash
export FACTCHECK_API_KEY=...   # Google Fact Check Tools API (gratis, dari Google Cloud Console)
export SERPAPI_KEY=...         # penelusuran gambar terbalik (Google Lens via SerpAPI), dipakai di tier Pro
uvicorn main:app --reload --port 8000
```

Di Windows PowerShell: `$env:FACTCHECK_API_KEY="..."`.

## Cara kerja singkat

Indeks Risiko Hoaks dihitung dari 7 kelompok sinyal: **konten** (angka korban tanpa sumber, bahasa provokatif, ajakan menyebarkan), **sumber** (media terverifikasi, akun pribadi, akun satire), **profil akun** (umur, jumlah pengikut), **pola penyebaran** (dibagikan jauh melebihi pengikut, banyak dibagikan tapi sedikit diskusi), **komentar** (bantahan, bantahan dari saksi lokasi, ironi), **jejak gambar**, dan **verifikasi eksternal** (artikel cek fakta). Skor digabung dengan bobot, lalu tiga sinyal paling berpengaruh ditampilkan sebagai alasan.

Versi ini adalah **MVP berbasis aturan** (lihat `backend/scoring.py`). Sesuai roadmap di proposal, aturan tersebut akan diganti model terlatih (IndoBERT untuk konten dan komentar, LightGBM untuk penggabungan skor).

## Batasan prototipe

- **Tier Gratis:** jumlah pengikut dan umur akun tidak terlihat di screenshot, jadi sinyal profil akun kosong. Angka interaksi hanya terbaca bila tampil di layar. Akurasi OCR bergantung pada ukuran teks dan tema layar.
- **Tier Pro:** pencarian balasan memakai *recent search* X API (7 hari terakhir), cocok untuk deteksi dini. Biaya baca sekitar US$0,005 per post dan US$0,010 per user, jadi satu cek dengan 200 balasan sekitar US$1.
- Tier Pro baru punya konektor X. Platform lain (Threads, Instagram, Facebook, TikTok, YouTube) sudah bisa diperiksa lewat tier Gratis; konektor Pro-nya menyusul sesuai izin API masing-masing.
- Seluruh konten di halaman demo dan server tiruan bersifat fiktif.

## Prototipe deteksi gambar ditimpa (opsional)

```bash
cd tools/tamper-detector
pip install -r requirements.txt
streamlit run app.py
```

Taruh gambar asli atau templat di `reference_db/` agar layer perbandingan bekerja.
