# Konteks Proyek Telisik

Dokumen ini merangkum latar belakang, keputusan, status, dan pekerjaan yang tersisa, supaya anggota tim (atau asisten AI di sesi lain) bisa langsung melanjutkan tanpa membaca ulang seluruh diskusi. Terakhir diperbarui: 6 Desember 2026.

## 1. Ringkasan

**Telisik** adalah ekstensi peramban untuk **deteksi dini hoaks**, diposisikan sebagai "Shazam untuk hoaks". Pengguna menekan satu pintasan (**Alt + Shift + T**) saat membuka unggahan di X. Saat ini diuji di X, dan jalur screenshot-nya berlaku untuk platform lain. Telisik menilai isi unggahan, sumber, angka interaksi, dan komentar, lalu menampilkan notifikasi **tingkat risiko** (rendah / sedang / tinggi) beserta **tiga alasan utama**.

Pembeda utamanya: Telisik tetap bisa menilai **hoaks yang belum pernah dibantah**, karena memakai sinyal penyebaran dan respons warganet, bukan hanya mencocokkan dengan basis data cek fakta. Keluarannya berupa **penilaian risiko, bukan vonis**. Keputusan dan pelabelan hoaks tetap di tangan manusia.

## 2. Lomba dan tenggat

- **Kompetisi:** Hackvidia, Arkavidia 11.0 (HMIF ITB). Tema: *human-centered AI*.
- **Berkas penyisihan:** proposal, lean canvas, video, Surat Orisinalitas bermaterai.
- **Tenggat penyisihan:** 6 Desember 2026, 23.59 WIB.
- **Bobot penilaian penyisihan:** Masalah & tema 20%, Inovasi & wireframe 20%, Rancangan AI 20%, Bisnis 15%, Dampak 15%, Penyampaian 10%.
- Di penyisihan, **kode yang berjalan tidak dinilai**; yang dinilai wireframe low-fidelity.
- **Bagian wajib proposal** menurut guidebook: Ringkasan Eksekutif; Latar Belakang dan Analisis Masalah; Deskripsi Solusi; Implementasi AI (domain AI dan alasannya); Desain UX dan Wireframe; Rencana Data; Rancangan Implementasi, Dampak, dan Keberlanjutan (tech stack, arsitektur, roadmap, kelayakan, skalabilitas, dampak, konsistensi dengan lean canvas).
- **Final:** produk dibangun dari nol selama 24 jam di lokasi. Aturan Hacking Day melarang membawa progres yang dibuat sebelumnya, jadi kode di repo ini adalah bukti konsep, bukan bahan yang dibawa ke final. Tanyakan ke panitia bila ragu.

## 3. Tim

Tim SIRI LARPER: Aulia Rachmat Aditya, Yesa Giventta Putra, Greg Ezra Sebastian Sitorus, Joeang Ikhsan Putra.

## 4. Riwayat keputusan

| Tahap | Keputusan | Alasan |
| --- | --- | --- |
| Ide awal | Deteksi gambar/teks yang ditimpa (ELA, noise, perbandingan dengan referensi) | Manipulasi gambar dengan AI makin mudah |
| Temuan riset | Watermark AI tidak bisa diandalkan sebagai lapisan utama | SynthID hanya mengenali model mitra tertentu; metadata C2PA mudah dihapus dan hilang saat di-screenshot |
| Usulan dipersempit ke penjual online (bukti transfer palsu) | **Ditolak tim** | Tim ingin fokus pada pencegahan berita palsu/hoaks |
| Arah baru | Deteksi hoaks dengan studi kasus hoaks Kendari–Papua, Desember 2026 | Kasus nyata dengan dampak besar |
| Riset pasar | Chatbot cek hoaks untuk masyarakat sudah ramai | Kalimasada (Mafindo + WhatsApp), Chatbot Anti Hoaks Kominfo, CekSumber, Circle to Search, berbagai ekstensi Chrome |
| Positioning | "Shazam untuk hoaks yang belum sempat dibantah" | Alat yang ada hanya kuat untuk hoaks yang sudah dibantah |
| Bentuk produk | Ekstensi Chrome untuk X (Threads, WhatsApp, dan ponsel masuk roadmap) | Satu pintasan dari halaman yang sedang dibuka; data diambil lewat screenshot (Gratis) atau API resmi (Pro) |
| Keluaran | Tingkat risiko + 3 alasan, bukan "benar/salah" | Vonis yang keliru berbahaya; sesuai prinsip *human-centered*; status hoaks pada isu sensitif bisa diperdebatkan |
| Mode | Cek cepat (± 1–5 dtk) dan Cek mendalam opsional (Gratis: pool screenshot; Pro: 200 balasan via API) | Menjaga rasa "satu pintasan", sambil memberi pilihan analisis lebih dalam |
| Gambar | Yang dinilai adalah **versi asli yang berbeda** dan asal akun satire, bukan banyaknya gambar serupa | Gambar suntingan yang viral juga tersalin berkali-kali; banyak foto asli disunting AI untuk candaan lalu dipercaya kelompok usia tua |
| Komentar | Ditambah deteksi **ironi** | Komentar bercanda yang tampak serius bisa terbaca sebagai dukungan |
| Deteksi gambar ditimpa | Dipertahankan hanya sebagai sinyal pendukung | Supaya fokus produk tetap pada hoaks |
| Model bisnis | Tier Gratis untuk publik; tier Pro berbayar (menutup biaya X API); pendapatan juga dari langganan dasbor (Diskominfo daerah, humas instansi, media, desk cek fakta), API per pemeriksaan, hibah/CSR | Komdigi diposisikan sebagai mitra data dan distribusi, bukan pembayar utama, agar independensi terjaga |
| Pintasan | Alt + Shift + T | Ctrl + Shift + T sudah dipakai Chrome untuk membuka tab yang tertutup |
| Akses data (6 Des) | **Dua tier, keduanya untuk semua platform.** Cek cepat selalu gratis (1 screenshot + OCR). Cek mendalam Gratis: *pool* screenshot komentar yang diisi pengguna (maks. 10). Cek mendalam Pro: **kuota umum** (1 cek = 1 kuota, platform apa pun); sumber data dipilih otomatis, API resmi bila ada konektor (sekarang X), selain itu *pool* hingga 30 screenshot | Ketentuan Layanan X melarang *scraping*/*crawling* dan otomatisasi peramban di luar API resmi; versi lama (membaca DOM + menggulir otomatis 200 komentar) termasuk *scraping*. Kuota umum dipilih agar paket Pro mudah dipahami dan tidak terikat satu platform |

## 5. Studi kasus: hoaks Kendari–Papua (Desember 2026)

- **1 Des:** beredar klaim di media sosial bahwa 18 mahasiswa Papua tewas dalam penyerangan dan pembakaran asrama di Kendari.
- **2 Des:** Polri membantah. Korban meninggal di Kendari satu hingga dua orang menurut keterangan aparat dan media.
- Kerusuhan menjalar ke Papua; laporan per 5 Des menyebut lebih dari 60 korban jiwa.
- **4 Des:** Bareskrim menangkap dua penyebar, yaitu pengelola akun Threads @juanmarpaung99 (±126 ribu pengikut) dan akun X @VitakurRonaldo (127 pengikut).

**Temuan yang menjadi dasar indeks risiko:**

- Akun penyebar klaim utama **bukan akun bodong**, tetapi akun pribadi kecil tanpa kredibilitas: 127 pengikut, sekitar 375 kali dibagikan, hanya 12 komentar. Jangkauannya tidak wajar untuk akun sekecil itu.
- Di unggahan akun **Olla Kambuway**, warga yang mengaku tinggal di Kendari langsung membantah di kolom komentar; pemilik akun menyebut mereka "buzzer". Artinya **komentar bisa menjadi sinyal awal**, sebelum bantahan resmi terbit.
- Identitas akun Olla tidak jelas: pemilik nama yang fotonya diduga dipakai menyatakan akun itu bukan miliknya, dan pihak lain mengaku akunnya diretas.
- Siapa pembuat pertama angka "18 tewas" **belum pernah dipastikan** secara resmi. Klaim di media sosial soal akun asalnya belum terverifikasi, jadi jangan dipakai di proposal.
- Riset pendukung: berita palsu menyebar lebih jauh dan lebih cepat daripada berita benar, terutama oleh manusia, bukan bot (Vosoughi dkk., 2018). Balasan pada berita palsu didominasi rasa takut, jijik, dan terkejut.

## 6. Indeks Risiko Hoaks: 7 kelompok sinyal

| Sinyal | Yang diukur |
| --- | --- |
| Konten | Angka korban tanpa sumber, bahasa provokatif, ajakan menyebarkan, huruf kapital |
| Sumber | Media terverifikasi, akun pribadi, atau akun satire; ada tidaknya tautan ke sumber resmi |
| Profil akun | Umur akun, jumlah pengikut |
| Penyebaran | Dibagikan dibanding pengikut; dibagikan dibanding komentar |
| Komentar | Bantahan, bantahan dari saksi lokasi, ironi, dukungan |
| Jejak gambar | Versi asli yang berbeda, kemunculan pertama, asal akun satire/meme |
| Verifikasi eksternal | Artikel cek fakta yang cocok (Google Fact Check Tools API) |

## 7. Status implementasi (jujur)

| Komponen | Prototipe sekarang | Rencana di proposal |
| --- | --- | --- |
| Pengambilan data Gratis | `chrome.tabs.captureVisibleTab` atas tindakan pengguna, OCR Tesseract (`ind+eng`) di `backend/ocr.py`; pool maks. 10 screenshot, komentar duplikat dibuang | Tesseract.js di peramban agar screenshot tidak perlu dikirim ke server |
| Platform dan kuota | Semua platform lewat jalur screenshot. Konektor API: X (`KONEKTOR_PRO` di `backend/main.py`, `adaKonektorApi` di `extension/background.js`). Kuota Pro di `backend/kuota.py` (file JSON + kode uji `demo-pro`, 100 cek/bulan) | Akun + pembayaran + basis data. Konektor berikutnya per platform. Catatan riset: Threads API membatasi pembacaan balasan pada unggahan milik sendiri dan *keyword search* butuh persetujuan; Meta Content Library hanya untuk peneliti/pemeriksa fakta. Kebijakan API TikTok dan YouTube perlu dicek sebelum dijanjikan |
| Pengambilan data Pro | `backend/xapi.py`: tweet lookup (public_metrics, author) + recent search `conversation_id:` hingga 200 balasan; diuji dengan `mock_x_api.py` | Ajukan akses X API "Public Utility" (gratis untuk aplikasi kepentingan publik); tambah Threads API setelah izin keyword search |
| Konten | Regex dan daftar kata | IndoBERT dilatih dengan dataset Mafindo |
| Komentar | Daftar kata, 5 kelas (ironi dicek paling dulu) | IndoBERT untuk sikap dan ironi; label awal dari LLM lalu dikoreksi tim |
| Profil akun | Kosong di tier Gratis (tidak terlihat di screenshot); terisi di tier Pro dari X API | Data dari platform |
| Jejak gambar | SerpAPI Google Lens (butuh API key), hanya tier Pro | pHash + CLIP, cari versi asli, perbandingan piksel |
| Forensik gambar | Alat terpisah di `tools/tamper-detector`, **belum terhubung** ke ekstensi | Sinyal pendukung dalam jejak gambar |
| Verifikasi | Google Fact Check Tools API (butuh API key) | Sama |
| Penggabungan skor | Rata-rata berbobot + aturan pengaman; ambang 0,55 / 0,30 | LightGBM + SHAP |
| Kalimat alasan | Templat dari aturan, **tanpa LLM** | LLM hanya merangkai 3 alasan teratas; tidak menentukan skor. Model LLM belum dipilih |

Hasil uji end-to-end di Chromium (6 Des):

| Skenario | Hasil |
| --- | --- |
| Gratis, cek cepat, unggahan hoaks fiktif | Risiko TINGGI, 1 screenshot, 2 komentar terbaca, ± 1 dtk |
| Gratis, cek mendalam (pool 4 screenshot) | Risiko TINGGI, 20 komentar terbaca, 3 saksi lokasi membantah, ± 4 dtk |
| Gratis, unggahan media fiktif | Risiko RENDAH |
| Pro, cek mendalam di X (server X API tiruan) | Risiko TINGGI, 160 balasan dari API, profil akun ikut terisi, sisa kuota 99/100 |
| Pro, cek mendalam di platform tanpa konektor | *Pool* Pro (maks. 30), 4 screenshot, 20 komentar, sisa kuota 98/100 |
| Pro, kode salah / kuota habis | Ditolak dengan pesan jelas; cek cepat tetap jalan |

## 8. Jawaban yang perlu disiapkan untuk juri

- **Apa bedanya dengan Kalimasada atau Circle to Search?** Alat itu bergantung pada bantahan atau informasi yang sudah ada di web. Telisik memakai sinyal penyebaran dan komentar, sehingga tetap memberi peringatan sebelum bantahan terbit.
- **Apakah ini scraping?** Tidak. Tier Gratis tidak membaca isi halaman dan tidak menggulir otomatis; yang diproses hanya screenshot yang diambil pengguna sendiri, sama seperti pengguna mengirim screenshot ke chatbot cek fakta. Tier Pro memakai X API resmi sesuai Ketentuan Layanan X.
- **Kalau bukan di X?** Kedua tier jalan di platform apa pun. Kuota Pro berlaku umum; di platform yang belum punya konektor API, cek mendalam Pro memakai *pool* screenshot yang lebih besar. Konektor API ditambah bertahap mengikuti izin tiap platform.
- **Kenapa ada tier berbayar?** Akses API resmi dikenai biaya (X: ± US$1 untuk satu cek dengan 200 balasan). Kuota Pro menutup biaya itu; publik tetap bisa memakai cek cepat dan cek mendalam Gratis.
- **Catatan harga:** biaya per cek berbeda jauh antarplatform (X lewat API ± US$1; jalur screenshot hampir hanya biaya server). Harga kuota harus memperhitungkan campuran ini. Opsi: batasi balasan API (100 balasan ± US$0,5), ajukan akses X "Public Utility", atau kuota lebih kecil.
- **Hoaks banyak beredar di HP dan WhatsApp, kenapa desktop?** MVP dimulai di desktop agar bisa membaca data halaman. Tangkapan layar dari ponsel bisa diperiksa lewat OCR, dan versi Android ada di roadmap.
- **Bagaimana dengan positif palsu?** Ambang konservatif, keluaran berupa tingkat risiko, dan tombol "hasil ini keliru".
- **Kenapa tidak memberi label hoaks?** Status hoaks, terutama pada isu sensitif seperti Papua, bisa diperdebatkan. Label resmi tetap merujuk lembaga cek fakta.
- **Kenapa tidak semua dianalisis dengan LLM?** Biaya dan waktu: satu unggahan bisa punya ratusan komentar, dan IndoBERT lebih cepat, murah, dan konsisten.

## 9. Pekerjaan tersisa sebelum tenggat

- [ ] Sebar survei (`laporan/survei.md`), lalu masukkan hasilnya ke proposal (bagian 2 dan 7.6) dan isi harga **[Rp X]** di proposal dan lean canvas.
- [ ] Pangkas proposal: versi Word sekitar 14 halaman, versi PDF 17 halaman. Pastikan sesuai batas halaman di guidebook.
- [ ] Hapus "@adit" di baris byline proposal versi Word.
- [ ] Putuskan nama: "Telisik" bentrok dengan portal berita telisik.co.id (Kendari), yang juga memberitakan kasus ini.
- [ ] Pilih satu LLM secara spesifik di proposal (mis. API komersial untuk MVP, dievaluasi ke model terbuka di tahap skala).
- [ ] Rekam video demo memakai halaman di `demo/` atau `demo-online/`.
- [ ] Siapkan Surat Orisinalitas bermaterai.
- [x] Pisahkan tier Gratis (screenshot + OCR + pool) dan Pro (X API) di kode.
- [ ] Perbarui proposal (3.1 mode, 5 wireframe, 6 rencana data, 7.4 keterbatasan, 7.6 biaya) dan lean canvas (revenue stream: kuota Pro umum lintas platform; cost: biaya API per cek).
- [ ] Perbarui `demo-online/` agar menampilkan pool screenshot dan pilihan tier.
- [ ] Cek ulang format semua berkas sesuai guidebook.

## 10. Peta repositori

| Path | Isi |
| --- | --- |
| `README.md` | Cara menjalankan di macOS, Linux, dan Windows |
| `laporan/` | Proposal (`.docx`, `.pdf`), Lean Canvas (`.png`, `.pdf`), `survei.md` |
| `backend/scoring.py` | Seluruh aturan sinyal dan penggabungan skor |
| `backend/main.py` | API FastAPI: `/analyze/gratis`, `/analyze/pro`, `/analyze`; cek fakta, penelusuran gambar |
| `backend/ocr.py` | Tier Gratis: OCR screenshot, ekstraksi unggahan dan komentar, gabung pool |
| `backend/xapi.py` | Konektor X API v2 (tier Pro) |
| `backend/kuota.py` | Kuota umum tier Pro (prototipe: file JSON) |
| `backend/mock_x_api.py` | Server X API tiruan (data fiktif) untuk uji dan video demo |
| `extension/` | Ekstensi Chrome: `background.js` (screenshot, pool, panggil API), `content.js` (hanya notifikasi), `popup` (pilih tier, kode Pro, sisa kuota) |
| `demo/` | Halaman uji meniru X (konten fiktif); jalankan dengan `python -m http.server 8080` |
| `demo-online/index.html` | Demo satu file tanpa backend; skor dihitung di peramban dengan aturan yang sama |
| `tools/tamper-detector/` | Prototipe deteksi gambar ditimpa (Streamlit) |

## 11. Sumber utama

1. Kompas.com (4 Des 2026). Bareskrim tangkap 2 orang penyebar hoaks 18 mahasiswa Papua tewas di Kendari. https://nasional.kompas.com/read/2026/12/04/13572931/bareskrim-tangkap-2-orang-penyebar-hoaks-18-mahasiswa-papua-tewas-di-kendari
2. PortalMadura (4 Des 2026). Data pengikut dan interaksi kedua akun. https://portalmadura.com/polri-tangkap-2-penyebar-hoaks-18-mahasiswa-papua-tewas-di-kendari-ini-jerat-hukumnya-348827
3. AFU.id (5 Des 2026). Akun-akun penyebar hoaks minta maaf; lebih dari 60 korban. https://afu.id/hukum-kriminal/akunakun-penyebar-hoaks-tragedi-papua-minta-maaf-setelah-puluhan-nyawa-melayang-netizen-tak-rela-tuntut-pertanggungjawaban-hukum
4. Unggahan Threads @olla_kambuway beserta komentar. https://www.threads.com/@olla_kambuway/post/DgaqlSVE7-q/
5. Beritasatu: klarifikasi Yolanda Kambuaya. https://www.beritasatu.com/nasional/3046127/viral-akun-olla-kambuway-soal-hoaks-papua-yolanda-buka-suara
6. Suara.com (2020). Chatbot Kalimasada. https://www.suara.com/tekno/2020/11/19/213156/cara-cek-hoaks-di-whatsapp
7. Vosoughi, Roy & Aral (2018). The spread of true and false news online. *Science*. https://politics.media.mit.edu/papers/Vosoughi_Science.pdf
8. Shu dkk. (2019). dEFEND: Explainable fake news detection. *KDD*. https://pike.psu.edu/publications/kdd19.pdf
9. Guess, Nagler & Tucker (2019). Prevalence and predictors of fake news dissemination on Facebook. *Science Advances*. https://pmc.ncbi.nlm.nih.gov/articles/6326755
10. Dataset fakenews-mafindo (Hugging Face). https://huggingface.co/datasets/nlp-brin-id/fakenews-mafindo

11. X Developer Platform: ketentuan layanan (larangan scraping) dan harga X API pay-per-use.

Daftar pustaka lengkap (19 sumber) ada di proposal.
