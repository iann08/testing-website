MEGA TOOLS - DEPLOY READY

LOCAL TERMUX:
pkg update && pkg install python git -y
cd ~/MEGATOOLS_PUBLIC
pip install -r requirements.txt
python app.py
Buka http://127.0.0.1:5000

DEPLOY RENDER:
1. Buat repository GitHub.
2. Upload semua isi folder project ini ke repository.
3. Render > New > Web Service > hubungkan repository.
4. Build Command: pip install -r requirements.txt
5. Start Command: gunicorn app:app --bind 0.0.0.0:$PORT
6. Deploy dan tunggu URL publik.

FITUR:
- Password, Base64, JSON, hash, UUID, URL encode/decode.
- Text analyzer, number converter, QR, timestamp, text case.
- Direct file link opener.
- Social media downloader untuk tautan publik Instagram, TikTok, dan YouTube menggunakan yt-dlp. Batas 100 MB per file, satu proses unduhan pada satu waktu.
- WhatsApp static sticker maker: konversi PNG/JPG/WEBP menjadi WEBP 512x512.

PENTING UNTUK DOWNLOADER:
Gunakan hanya video milikmu atau konten yang pemiliknya memberi izin untuk diunduh. Fitur ini tidak menggunakan login/cookies dan tidak mengakali DRM, konten privat, paywall, atau pembatasan akses. Pengunduhan dapat gagal karena perubahan platform, wilayah, usia, atau ketersediaan konten. Patuhi hak cipta serta ketentuan Instagram, TikTok, dan YouTube.

CATATAN HOSTING:
Hosting gratis dapat membatasi waktu proses, memori, dan ukuran transfer; unduhan besar mungkin gagal. Server ini tidak ditujukan untuk trafik berat. Sebelum membuka untuk publik, tambahkan rate limit, autentikasi bila diperlukan, monitoring, kebijakan privasi, dan proteksi abuse. Jangan mengirim atau menyimpan data sensitif.
