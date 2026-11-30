import os
import io
import re
import json
import uuid
import base64
import hashlib
import secrets
import string
import urllib.parse
import tempfile
import shutil
import threading
from pathlib import Path
from datetime import datetime, timezone

from flask import Flask, render_template, request, jsonify, send_file
import qrcode
from PIL import Image, ImageOps, UnidentifiedImageError

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
HASHES = {"md5", "sha1", "sha256", "sha384", "sha512"}
SOCIAL_DOMAINS = ("instagram.com", "tiktok.com", "youtube.com", "youtu.be")
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024  # 100 MB per request
_DOWNLOAD_LOCK = threading.Lock()


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="File terlalu besar. Batas maksimal upload 8 MB."), 413


@app.route("/")
def home():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify(status="ok", app="MEGA TOOLS")


@app.post("/api/password")
def password():
    d = request.get_json(silent=True) or {}
    try:
        n = int(d.get("length", 18))
    except (TypeError, ValueError):
        return jsonify(error="Panjang harus angka."), 400
    if not 8 <= n <= 64:
        return jsonify(error="Panjang harus 8-64 karakter."), 400
    chars = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
    return jsonify(result="".join(secrets.choice(chars) for _ in range(n)))


@app.post("/api/base64")
def base64_tool():
    d = request.get_json(silent=True) or {}
    value = str(d.get("text", ""))
    try:
        if d.get("action") == "decode":
            result = base64.b64decode(value, validate=True).decode("utf-8")
        else:
            result = base64.b64encode(value.encode()).decode()
        return jsonify(result=result)
    except Exception:
        return jsonify(error="Base64 tidak valid atau bukan teks UTF-8."), 400


@app.post("/api/json")
def json_tool():
    d = request.get_json(silent=True) or {}
    try:
        result = json.dumps(json.loads(str(d.get("text", ""))), indent=2, ensure_ascii=False)
        return jsonify(result=result)
    except json.JSONDecodeError as e:
        return jsonify(error=f"JSON salah pada baris {e.lineno}, kolom {e.colno}: {e.msg}"), 400


@app.post("/api/hash")
def hash_tool():
    d = request.get_json(silent=True) or {}
    algo = str(d.get("algorithm", "sha256")).lower()
    if algo not in HASHES:
        return jsonify(error="Algoritma tidak didukung."), 400
    return jsonify(result=hashlib.new(algo, str(d.get("text", "")).encode()).hexdigest())


@app.post("/api/uuid")
def uuid_tool():
    return jsonify(result=str(uuid.uuid4()))


@app.post("/api/url")
def url_tool():
    d = request.get_json(silent=True) or {}
    value = str(d.get("text", ""))
    result = urllib.parse.unquote(value) if d.get("action") == "decode" else urllib.parse.quote(value, safe="")
    return jsonify(result=result)


@app.post("/api/analyze")
def analyze():
    value = str((request.get_json(silent=True) or {}).get("text", ""))
    paras = [p for p in re.split(r"\n\s*\n", value.strip()) if p] if value.strip() else []
    return jsonify(result={
        "characters": len(value),
        "characters_no_spaces": len(re.sub(r"\s", "", value)),
        "words": len(value.split()),
        "lines": len(value.splitlines()),
        "paragraphs": len(paras),
    })


@app.post("/api/number")
def number():
    try:
        n = int(str((request.get_json(silent=True) or {}).get("number", "")).strip(), 10)
    except ValueError:
        return jsonify(error="Masukkan bilangan bulat yang valid."), 400
    if abs(n) > 10**100:
        return jsonify(error="Angka terlalu besar."), 400
    return jsonify(result={"decimal": str(n), "binary": bin(n), "octal": oct(n), "hexadecimal": hex(n)})


@app.post("/api/qr")
def qr():
    value = str((request.get_json(silent=True) or {}).get("text", "")).strip()
    if not value:
        return jsonify(error="Masukkan teks atau URL."), 400
    if len(value) > 2000:
        return jsonify(error="Maksimal 2000 karakter."), 400
    img = qrcode.make(value)
    out = io.BytesIO()
    img.save(out, format="PNG")
    out.seek(0)
    return send_file(out, mimetype="image/png", download_name="mega-tools-qr.png")


@app.post("/api/timestamp")
def timestamp():
    try:
        n = int(str((request.get_json(silent=True) or {}).get("timestamp", "")).strip())
        dt = datetime.fromtimestamp(n, tz=timezone.utc)
        return jsonify(result={"utc": dt.strftime("%Y-%m-%d %H:%M:%S UTC"), "iso": dt.isoformat()})
    except (ValueError, OverflowError, OSError):
        return jsonify(error="Timestamp tidak valid."), 400


def identify_social_url(raw_url):
    """Only accept normal public links from the three requested platforms."""
    if len(raw_url) > 2000:
        raise ValueError("Tautan terlalu panjang.")
    parsed = urllib.parse.urlparse(raw_url)
    host = (parsed.hostname or "").lower().rstrip(".")
    allowed = any(host == domain or host.endswith("." + domain) for domain in SOCIAL_DOMAINS)
    try:
        port = parsed.port
    except ValueError:
        raise ValueError("Port URL tidak valid.")
    if parsed.scheme != "https" or not host or not allowed or parsed.username or parsed.password or port not in (None, 443):
        raise ValueError("Masukkan URL HTTPS normal dari Instagram, TikTok, atau YouTube.")
    return parsed


@app.post("/api/social-link")
def social_link():
    d = request.get_json(silent=True) or {}
    raw = str(d.get("url", "")).strip()
    try:
        u = identify_social_url(raw)
        host = (u.hostname or "").lower()
        if host == "instagram.com" or host.endswith(".instagram.com"):
            platform = "Instagram"
            note = "Gunakan untuk konten milikmu atau yang sudah mendapat izin dari pemiliknya."
        elif host == "tiktok.com" or host.endswith(".tiktok.com"):
            platform = "TikTok"
            note = "Gunakan untuk konten milikmu atau yang sudah mendapat izin dari pemiliknya."
        else:
            platform = "YouTube"
            note = "Gunakan untuk video milikmu atau yang sudah mendapat izin dari pemiliknya."
        return jsonify(platform=platform, url=u.geturl(), note=note)
    except ValueError as e:
        return jsonify(error=str(e)), 400


@app.post("/api/social-download")
def social_download():
    d = request.get_json(silent=True) or {}
    raw_url = str(d.get("url", "")).strip()
    if d.get("authorized") is not True:
        return jsonify(error="Centang konfirmasi bahwa kamu punya hak atau izin untuk mengunduh konten ini."), 400
    try:
        parsed = identify_social_url(raw_url)
    except ValueError as e:
        return jsonify(error=str(e)), 400

    quality = str(d.get("quality", "best"))
    formats = {
        "best": "best[ext=mp4]/best",
        "720": "best[height<=720][ext=mp4]/best[height<=720]/best",
        "480": "best[height<=480][ext=mp4]/best[height<=480]/best",
        "360": "best[height<=360][ext=mp4]/best[height<=360]/best",
    }
    if quality not in formats:
        return jsonify(error="Pilihan kualitas tidak valid."), 400

    # Keep a small shared host from running several large downloads at once.
    if not _DOWNLOAD_LOCK.acquire(blocking=False):
        return jsonify(error="Downloader sedang dipakai. Coba lagi setelah proses sebelumnya selesai."), 429

    workdir = tempfile.mkdtemp(prefix="mega-media-")
    try:
        try:
            import yt_dlp
        except ImportError:
            shutil.rmtree(workdir, ignore_errors=True)
            _DOWNLOAD_LOCK.release()
            return jsonify(error="Modul yt-dlp belum terpasang. Jalankan: pip install -r requirements.txt"), 503

        options = {
            "format": formats[quality],
            "outtmpl": os.path.join(workdir, "%(title).80s-%(id)s.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "restrictfilenames": True,
            "max_filesize": MAX_DOWNLOAD_BYTES,
            "socket_timeout": 20,
            "retries": 1,
            "fragment_retries": 1,
            "extractor_retries": 1,
            "cachedir": False,
            "continuedl": False,
            "overwrites": False,
            "writethumbnail": False,
            "writeinfojson": False,
            "writesubtitles": False,
            "writeautomaticsub": False,
        }
        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([parsed.geturl()])

        downloaded = [p for p in Path(workdir).iterdir() if p.is_file() and not p.name.endswith((".part", ".ytdl"))]
        if not downloaded:
            raise RuntimeError("File hasil unduhan tidak ditemukan. Konten mungkin tidak tersedia untuk diunduh.")
        filepath = max(downloaded, key=lambda p: p.stat().st_size)
        if filepath.stat().st_size > MAX_DOWNLOAD_BYTES:
            raise RuntimeError("File melebihi batas 100 MB.")

        response = send_file(
            str(filepath),
            as_attachment=True,
            download_name=filepath.name,
            conditional=True,
        )

        def cleanup_download():
            shutil.rmtree(workdir, ignore_errors=True)
            if _DOWNLOAD_LOCK.locked():
                _DOWNLOAD_LOCK.release()

        response.call_on_close(cleanup_download)
        return response
    except Exception as e:
        shutil.rmtree(workdir, ignore_errors=True)
        if _DOWNLOAD_LOCK.locked():
            _DOWNLOAD_LOCK.release()
        message = str(e).strip() or "Unduhan gagal."
        # Avoid returning long extractor/debug traces to the browser.
        message = message.splitlines()[0][:220]
        return jsonify(error="Unduhan gagal: " + message + " Pastikan tautan publik dan konten boleh diunduh."), 400


@app.post("/api/sticker")
def sticker():
    f = request.files.get("image")
    if not f:
        return jsonify(error="Pilih gambar terlebih dahulu."), 400
    try:
        with Image.open(f.stream) as source:
            if source.width * source.height > 30_000_000:
                return jsonify(error="Resolusi gambar terlalu besar. Maksimal 30 megapiksel."), 400
            im = ImageOps.exif_transpose(source).convert("RGBA")
        im.thumbnail((512, 512), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        x = (512 - im.width) // 2
        y = (512 - im.height) // 2
        canvas.alpha_composite(im, (x, y))

        # Compress while keeping the WhatsApp static-sticker canvas at 512x512.
        out = io.BytesIO()
        for quality in (88, 78, 68, 58, 48, 38, 30):
            out.seek(0)
            out.truncate(0)
            canvas.save(out, format="WEBP", quality=quality, method=6)
            if out.tell() <= 100_000:
                break
        if out.tell() > 100_000:
            return jsonify(error="Ukuran stiker masih di atas 100 KB. Coba gambar yang lebih sederhana."), 400
        out.seek(0)
        return send_file(out, mimetype="image/webp", as_attachment=True, download_name="stiker-whatsapp.webp")
    except (UnidentifiedImageError, OSError, ValueError):
        return jsonify(error="File gambar tidak valid. Gunakan PNG, JPG, atau WEBP."), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
