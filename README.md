# Telisik — Deteksi Dini Hoaks dalam Satu Pintasan

Ekstensi peramban yang menilai **risiko hoaks** sebuah unggahan media sosial dalam satu pintasan (**Alt + Shift + T**). Telisik membaca isi unggahan, profil akun, pola penyebaran, dan komentar, lalu menampilkan notifikasi tingkat risiko (rendah / sedang / tinggi) beserta tiga alasan utamanya. Penilaian risiko, bukan vonis: keputusan tetap di tangan pengguna.

Proyek ini disiapkan untuk **Hackvidia, Arkavidia 11.0 ITB** oleh Tim SIRI LARPER:
Aulia Rachmat Aditya · Yesa Giventta Putra · Greg Ezra Sebastian Sitorus · Joeang Ikhsan Putra.

Latar belakang, riwayat keputusan, status implementasi, dan pekerjaan yang tersisa ada di [`CONTEXT.md`](CONTEXT.md).

## Isi repositori

| Folder | Isi |
| --- | --- |
| `laporan/` | Proposal (`.docx` dan `.pdf`), Lean Canvas (`.png` dan `.pdf`), daftar pertanyaan survei |
| `backend/` | API FastAPI yang menghitung Indeks Risiko Hoaks dari 7 kelompok sinyal |
| `extension/` | Ekstensi Chrome (Manifest V3): pintasan, pembaca halaman, notifikasi |
| `demo/` | Dua halaman uji yang meniru struktur unggahan X (konten fiktif) |
| `demo-online/` | Versi demo satu file yang berjalan tanpa backend dan tanpa ekstensi |
| `tools/tamper-detector/` | Prototipe deteksi gambar yang ditimpa (ELA, noise, perbandingan dengan referensi), sinyal pendukung |

## Cara tercepat melihat demo (tanpa instal apa pun)

Buka `demo-online/index.html` di Chrome (klik dua kali file-nya). Pilih unggahan, lalu tekan **Alt + Shift + T** atau klik **Jalankan Telisik**. Skor dihitung di halaman itu dengan aturan yang sama dengan backend.

## Menjalankan prototipe lengkap (backend + ekstensi)

Kebutuhan: Python 3.10 atau lebih baru dan Google Chrome.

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
3. Buka `http://localhost:8080/hoaks.html`, lalu tekan **Alt + Shift + T**.
4. Coba juga `http://localhost:8080/berita.html` sebagai pembanding (risiko rendah).
5. Pada notifikasi, klik **Cek mendalam** untuk memuat lebih banyak komentar (hingga 200, maks. sekitar 30 detik).

Jika pintasan tidak bekerja, atur ulang di `chrome://extensions/shortcuts`.

### Sinyal opsional (butuh API key)

Tanpa kunci ini, demo tetap berjalan dengan 5 dari 7 sinyal.

```bash
export FACTCHECK_API_KEY=...   # Google Fact Check Tools API (gratis, dari Google Cloud Console)
export SERPAPI_KEY=...         # penelusuran gambar terbalik (Google Lens via SerpAPI), dipakai di mode mendalam
uvicorn main:app --reload --port 8000
```

Di Windows PowerShell: `$env:FACTCHECK_API_KEY="..."`.

## Cara kerja singkat

Indeks Risiko Hoaks dihitung dari 7 kelompok sinyal: **konten** (angka korban tanpa sumber, bahasa provokatif, ajakan menyebarkan), **sumber** (media terverifikasi, akun pribadi, akun satire), **profil akun** (umur, jumlah pengikut), **pola penyebaran** (dibagikan jauh melebihi pengikut, banyak dibagikan tapi sedikit diskusi), **komentar** (bantahan, bantahan dari saksi lokasi, ironi), **jejak gambar**, dan **verifikasi eksternal** (artikel cek fakta). Skor digabung dengan bobot, lalu tiga sinyal paling berpengaruh ditampilkan sebagai alasan.

Versi ini adalah **MVP berbasis aturan** (lihat `backend/scoring.py`). Sesuai roadmap di proposal, aturan tersebut akan diganti model terlatih (IndoBERT untuk konten dan komentar, LightGBM untuk penggabungan skor).

## Batasan prototipe

- Di X asli, jumlah pengikut dan umur akun tidak tampil di halaman unggahan, sehingga sinyal profil akun kosong. Halaman demo menyediakan data tersebut.
- Struktur halaman X dapat berubah sewaktu-waktu; untuk video demo gunakan halaman di folder `demo/`.
- Threads belum didukung.
- Seluruh konten di halaman demo bersifat fiktif.

## Prototipe deteksi gambar ditimpa (opsional)

```bash
cd tools/tamper-detector
pip install -r requirements.txt
streamlit run app.py
```

Taruh gambar asli atau templat di `reference_db/` agar layer perbandingan bekerja.
