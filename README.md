# Telisik — Deteksi Dini Hoaks dalam Satu Pintasan

Ekstensi peramban yang menilai **risiko hoaks** sebuah unggahan media sosial dalam satu pintasan (**Alt + Shift + T**). Telisik menilai isi unggahan, sumber, pola penyebaran, dan komentar, lalu menampilkan notifikasi tingkat risiko (rendah / sedang / tinggi) beserta tiga alasan utamanya. Penilaian risiko, bukan vonis: keputusan tetap di tangan pengguna.

Ada dua tier, dan keduanya berlaku di **semua platform** (X, Threads, Instagram, Facebook, TikTok, YouTube, maupun screenshot grup WhatsApp):

| | Gratis | Pro |
| --- | --- | --- |
| **Cek cepat** | Gratis, tanpa batas: 1 screenshot layar, dibaca OCR (Tesseract) | Sama (tidak memotong kuota) |
| **Cek mendalam** | Pengguna menggulir sendiri ke komentar dan menambah screenshot satu per satu ke *pool* (maks. 10) | **1 kuota umum per cek**, di platform mana pun. Sumber data dipilih otomatis: API resmi bila platform punya konektor (sekarang **X API v2**: profil akun + hingga 200 balasan), selain itu *pool* hingga 30 screenshot |
| **Batas** | - | Kuota per bulan (prototipe: 100, atur dengan `KUOTA_PRO`) |

Ekstensi **tidak membaca isi halaman dan tidak menggulir otomatis**; yang diproses hanya screenshot yang diambil atas tindakan pengguna, atau data dari API resmi. Ini karena platform seperti X melarang *scraping* dan otomatisasi peramban di luar API resmi.

Proyek ini disiapkan untuk **Hackvidia, Arkavidia 11.0 ITB** oleh Tim SIRI LARPER:
Aulia Rachmat Aditya · Yesa Giventta Putra · Greg Ezra Sebastian Sitorus · Joeang Ikhsan Putra.

Latar belakang, riwayat keputusan, status implementasi, dan pekerjaan yang tersisa ada di [`CONTEXT.md`](CONTEXT.md).

## Isi repositori

| Folder | Isi |
| --- | --- |
| `laporan/` | Proposal (`.docx` dan `.pdf`), Lean Canvas (`.png` dan `.pdf`), daftar pertanyaan survei |
| `backend/` | API FastAPI: `scoring.py` (7 kelompok sinyal), `ocr.py` (jalur screenshot), `xapi.py` (konektor X API), `kuota.py` (kuota Pro), `mock_x_api.py` (X API tiruan untuk uji) |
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

### 4. Mencoba tier Pro (tanpa token X, pakai server tiruan)

```bash
cd backend
uvicorn mock_x_api:app --port 9000          # terminal ketiga
X_BEARER_TOKEN=uji X_API_BASE=http://localhost:9000/2 uvicorn main:app --port 8000
```

1. Klik ikon Telisik, pilih **Pro**, isi kode langganan `demo-pro` (kode uji, atur dengan `KODE_PRO_DEMO`).
2. Buka `http://localhost:8080/hoaks.html#/status/1234567890` (dianggap halaman X), tekan **Alt + Shift + T**, lalu **Cek mendalam**: data diambil dari API, sisa kuota berkurang 1.
3. Buka `http://localhost:8080/berita.html` (dianggap platform tanpa konektor), klik **Cek mendalam**: muncul *pool* Pro (maks. 30), lalu **Analisis** memotong 1 kuota.

Dengan token sungguhan, cukup isi `X_BEARER_TOKEN` dan buka unggahan asli di x.com. Windows PowerShell: `$env:X_BEARER_TOKEN="uji"; $env:X_API_BASE="http://localhost:9000/2"`.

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
- **Tier Pro:** kuota disimpan di `kuota.json` dengan kode langganan uji (belum ada akun dan pembayaran). Konektor X memakai *recent search* (7 hari terakhir), cocok untuk deteksi dini. Biaya baca X API sekitar US$0,005 per post dan US$0,010 per user, jadi satu cek dengan 200 balasan sekitar US$1; harga kuota Pro harus memperhitungkan ini.
- Konektor API baru ada untuk X. Di platform lain, cek mendalam Pro memakai *pool* screenshot (30) sampai konektornya tersedia sesuai izin API masing-masing.
- Seluruh konten di halaman demo dan server tiruan bersifat fiktif.

## Prototipe deteksi gambar ditimpa (opsional)

```bash
cd tools/tamper-detector
pip install -r requirements.txt
streamlit run app.py
```

Taruh gambar asli atau templat di `reference_db/` agar layer perbandingan bekerja.
