"""ASCII EYE
Folder mein rakho : ascii_eye.py, ascii_eye.html, eye.MP4, pic.jpeg
Install (ek baar) : python -m pip install opencv-python numpy
Chalao            : python ascii_eye.py
Kya hoga          : ascii_eye.txt banegi aur 3D video browser mein apne aap chalegi
Band karna        : terminal mein Ctrl + C
"""
import socket
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    sys.exit("Pehle ye chalao:  python -m pip install opencv-python numpy")

FOLDER = Path(__file__).resolve().parent
HTML = FOLDER / "ascii_eye.html"
TXT = FOLDER / "ascii_eye.txt"
WIDTH = 200  # txt art ki chaudai: bada number = zyada detail
CHARS = " .'`,:;i!l+_-?1tfjrxnvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"  # andhere se ujale tak

BANNER = r"""
    _    ____   ____ ___ ___   _______   _______
   / \  / ___| / ___|_ _|_ _| | ____\ \ / / ____|
  / _ \ \___ \| |    | | | |  |  _|  \ V /|  _|
 / ___ \ ___) | |___ | | | |  | |___  | | | |___
/_/   \_\____/ \____|___|___| |_____| |_| |_____|
"""


def find_video():
    for f in FOLDER.iterdir():
        if f.name.lower() == "eye.mp4":
            return f
    sys.exit(f"eye.MP4 is folder mein rakho: {FOLDER}")


def find_photo():
    """pic.jpeg, pic.jpg, pic.png, pic.webp (ya galti se pic.jpeg.jpeg) dhoondo."""
    for f in sorted(FOLDER.iterdir()):
        name = f.name.lower()
        if name.startswith("pic.") and name.endswith((".jpeg", ".jpg", ".png", ".webp")):
            return f
    return None


def best_frame(video):
    """Video ke sabse saaf frame ko chuno (aankhein khuli aur sharp)."""
    cap = cv2.VideoCapture(str(video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    step = max(1, total // 40)
    best, score, i = None, -1.0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % step == 0:
            sharp = cv2.Laplacian(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
            if sharp > score:
                best, score = frame, sharp
        i += 1
    cap.release()
    if best is None:
        sys.exit("eye.MP4 khul nahi rahi.")
    return best


def make_txt(frame):
    h, w = frame.shape[:2]
    rows = max(10, round(WIDTH * h / w * 0.5))  # character lamba hota hai, isliye aadha
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, (WIDTH, rows), interpolation=cv2.INTER_AREA)
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)  # contrast
    soft = cv2.GaussianBlur(gray, (0, 0), 1.0)
    gray = cv2.addWeighted(gray, 1.8, soft, -0.8, 0)                        # dhaar (sharpness)
    index = gray.astype(int) * (len(CHARS) - 1) // 255

    line = "+" + "=" * (WIDTH + 2) + "+"
    center = lambda text: "| " + text.center(WIDTH) + " |"
    banner = BANNER.strip("\n").split("\n")
    pad = max(map(len, banner))
    out = [line, center("")]
    out += [center(b.ljust(pad)) for b in banner]
    out += [center(""), center("<<<  S Y S T E M   O N L I N E  >>>"), line]
    out += ["| " + "".join(CHARS[i] for i in row) + " |" for row in index]
    out += [line, center(f"[ {WIDTH} x {rows} = {WIDTH * rows:,} CHARACTERS ]   [ MADE WITH PYTHON ]"), line]
    TXT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("Ban gayi:", TXT.name)


def serve(video):
    files = {
        "/": (HTML, "text/html; charset=utf-8"),
        "/ascii_eye.html": (HTML, "text/html; charset=utf-8"),
        "/eye.mp4": (video, "video/mp4"),
    }

    class Handler(BaseHTTPRequestHandler):  # sirf yahi files bahar jaati hain
        def do_GET(self):
            name = self.path.split("?")[0].lower()
            item = files.get(name)
            if name == "/pic.jpeg":  # video ke baad dikhne wali photo
                f = find_photo()
                if f:
                    kind = {".png": "image/png", ".webp": "image/webp"}.get(f.suffix.lower(), "image/jpeg")
                    item = (f, kind)
            if not item:
                return self.send_error(404)
            data = item[0].read_bytes()
            start, end, status = 0, len(data) - 1, 200
            want = self.headers.get("Range", "")  # iPhone video ko tukdon mein maangta hai
            if want.startswith("bytes="):
                a, _, b = want[6:].partition("-")
                if a.isdigit():
                    start = int(a)
                    end = min(int(b), end) if b.isdigit() else end
                    status = 206
            try:
                self.send_response(status)
                self.send_header("Content-Type", item[1])
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(max(0, end - start + 1)))
                if status == 206:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{len(data)}")
                self.end_headers()
                self.wfile.write(data[start:end + 1])
            except ConnectionError:
                pass  # browser ne beech mein connection band kiya, koi baat nahi

        def log_message(self, *args):
            pass

    ThreadingHTTPServer.allow_reuse_address = False
    for port in range(8000, 8011):
        try:
            server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
            break
        except OSError:
            continue
    else:
        sys.exit("Port khali nahi hai. Purana terminal band karke dobara chalao.")

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))  # sirf apna WiFi IP pata karne ke liye
            ip = s.getsockname()[0]
    except OSError:
        ip = None

    print(f"\nLaptop : http://localhost:{port}")
    if ip:
        print(f"Phone  : http://{ip}:{port}   (same WiFi)")
    print("Band karne ke liye Ctrl + C\n")
    webbrowser.open(f"http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Band.")


def main():
    if not HTML.exists():
        sys.exit("ascii_eye.html is folder mein rakho.")
    video = find_video()
    photo = find_photo()
    if photo:
        print("Photo mil gayi:", photo.name, "(video ke baad dikhegi)")
    else:
        print("PHOTO NAHI MILI! pic.jpeg is folder mein rakho:", FOLDER)
    make_txt(best_frame(video))
    serve(video)


if __name__ == "__main__":
    main()