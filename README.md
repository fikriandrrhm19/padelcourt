# PadelCourt

Aplikasi web **Pemesanan dan Manajemen Venue Padel** (*Padel Venue Booking and Management System*) untuk tugas kelompok mata kuliah **Web Application Development** (Topik: Sports Venue Booking — Kelompok 1).

> **Status saat ini:** **Phase 0 — Fondasi Repositori & Lingkungan.** Belum ada kode aplikasi, endpoint API, migrasi database, atau halaman UI yang diimplementasikan.

## Ruang Lingkup Produk

- **Customer:** Menjelajahi venue dan lapangan padel, melihat harga hari kerja/akhir pekan (IDR bulat), memeriksa ketersediaan per tanggal (`Asia/Jakarta`), membuat booking 1–4 jam penuh, memantau riwayat booking, serta membatalkan booking `pending`.
- **Venue Manager:** Mengelola lapangan, harga, dan jam operasional pada venue yang ditugaskan; menyetujui, menolak, membatalkan (`pending`/`confirmed`), atau menyelesaikan booking; mencatat pembayaran simulasi (tanpa payment gateway); serta melihat ringkasan okupansi.
- **Anti-clash transaksional:** Mencegah dua booking aktif (`pending`/`confirmed`) tumpang tindih pada lapangan yang sama menggunakan transaksi PostgreSQL.
- **Visual & bahasa:** Antarmuka pengguna berbahasa Indonesia; identifier kode/API berbahasa Inggris. Seluruh gambar olahraga wajib menampilkan **padel asli** (dinding kaca, pagar mesh, raket padel solid/berlubang — bukan tenis).

## Stack Teknologi

- **Frontend:** Vue 3, Vite, Vue Router, Pinia, HTML semantik, CSS Grid/Flexbox, CSS custom properties.
- **Backend:** Python FastAPI, Pydantic, Uvicorn.
- **Database:** PostgreSQL, SQLAlchemy 2.x, Alembic.
- **Keamanan:** Hash password `bcrypt` & JWT bearer authentication.
- **Dokumentasi API:** OpenAPI / Swagger UI (FastAPI).
- **Version control:** Git & GitHub (`main` + feature branches + Pull Requests).

## Struktur Repositori

```text
padelcourt/
├── frontend/          # Aplikasi Vue 3 + Vite (Phase 1+)
│   ├── public/images/ # Aset gambar padel terverifikasi + ASSETS.md
│   └── src/           # assets, styles, services, stores, router, layouts, components, views, utils
├── backend/           # Layanan REST API FastAPI (Phase 2+)
│   ├── app/           # core, db, models, schemas, api, services, utils
│   ├── alembic/       # Migrasi database PostgreSQL
│   ├── tests/         # Unit, integration, dan concurrency tests (PostgreSQL)
│   ├── requirements.txt
│   └── requirements-dev.txt
├── docs/              # Arsitektur, traceability mata kuliah, checklist progres
├── .env.example       # Template variabel lingkungan (tanpa kredensial asli)
└── .gitignore
```

## Dokumentasi Proyek

- [docs/architecture.md](docs/architecture.md) — Alur client-server, contoh trace HTTP untuk DevTools, standar modularitas, dan konvensi uang/zona waktu.
- [docs/course-traceability.md](docs/course-traceability.md) — Matriks traceability ke materi kuliah (Session 1, Session 2, Git & GitHub Setup).
- [docs/progress-checklist.md](docs/progress-checklist.md) — Checklist progres dan verifikasi per fase (Phase 0–8).
- [frontend/public/images/ASSETS.md](frontend/public/images/ASSETS.md) — Register verifikasi & lisensi gambar padel.

## Tim Kelompok (5 Anggota — Draf Awal)

- Ikhsan Budi Prayitno (Leader) — Koordinasi, analisis sistem, QA/review
- Vincent — UI/UX, token desain, verifikasi gambar padel
- Fikri Andra Irham — Backend inti, anti-clash, integrasi & deployment
- Claudya Olivia Octora — Dokumentasi, panduan pengguna, laporan & presentasi
- Audi Ammar Abdullah — Database, migrasi, pengujian PostgreSQL & integrasi frontend

## Catatan Lingkungan Pengembangan (Terukur saat Phase 0)

- Sistem menggunakan alur kerja berurutan hemat memori (tidak menjalankan semua layanan dan build berat sekaligus tanpa evaluasi resource).
- Server pengembangan lokal wajib hanya di-bind ke `127.0.0.1`.
- Prasyarat yang perlu tersedia sebelum fase berikutnya: `pip` (untuk virtualenv Python), Node.js/npm (untuk Phase 1), serta PostgreSQL (untuk Phase 2 dan pengujian konkurensi).
