"""
Final end-to-end verification for AEGIS video playback fix.
"""
import requests, os, subprocess, imageio_ffmpeg, sys

# Force UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BASE = "http://localhost:8000"
PROCESSED_DIR = r"D:\untra backup project\backend\uploads\processed"

SESSIONS = [
    ("c78de0b3-fe5e-43fc-bb45-b21fe7b8e3e7", "test agg.mp4 (CURRENT)"),
    ("07eed9b8-6ac1-4d18-9058-a15ba1ef86db", "test agg.mp4 (older)"),
    ("19f7c5c5-4425-4463-9361-c7ef788e38a6", "police sample.mp4"),
]

def get_codec(filepath):
    cmd = [FFMPEG, "-i", filepath]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for line in res.stderr.splitlines():
        if "Video:" in line:
            return line.strip()
    return "NOT FOUND"

print("=" * 65)
print("AEGIS VIDEO PLAYBACK - FINAL VERIFICATION REPORT")
print("=" * 65)

all_pass = True

for sid, label in SESSIONS:
    fname = f"{sid}_processed.mp4"
    fpath = os.path.join(PROCESSED_DIR, fname)
    url = f"{BASE}/uploads/processed/{fname}"

    print(f"\nSession: {label}")
    print(f"  File:  {fname}")

    if os.path.exists(fpath):
        size = os.path.getsize(fpath)
        print(f"  Size:  {size:,} bytes  OK")
    else:
        print(f"  File MISSING  FAIL")
        all_pass = False
        continue

    codec = get_codec(fpath)
    is_h264 = "h264" in codec.lower() or "avc1" in codec.lower()
    print(f"  Codec: {codec[:100]}")
    print(f"  H264:  {'PASS - browser compatible' if is_h264 else 'FAIL - still mpeg4/mp4v'}")
    if not is_h264:
        all_pass = False

    try:
        r = requests.get(url, headers={"Range": "bytes=0-1023"}, timeout=10)
        body = r.content
        is_mp4_box = len(body) >= 8 and body[4:8] in [b'ftyp', b'moov', b'mdat']
        print(f"  HTTP:  {r.status_code} | {r.headers.get('Content-Type')} | Accept-Ranges: {r.headers.get('Accept-Ranges')}")
        print(f"  Body:  {body[:8].hex()} | Valid MP4 box: {'PASS' if is_mp4_box else 'FAIL'}")
        if r.status_code not in (200, 206) or not is_mp4_box:
            all_pass = False
    except Exception as e:
        print(f"  HTTP:  ERROR - {e}  FAIL")
        all_pass = False

print(f"\nKnown-good lavfi testsrc H.264:")
test_url = f"{BASE}/uploads/processed/known_good_test.mp4"
try:
    r2 = requests.get(test_url, headers={"Range": "bytes=0-1023"}, timeout=10)
    body2 = r2.content
    ok2 = r2.status_code in (200, 206) and b'ftyp' in body2[:12]
    print(f"  URL:   {test_url}")
    print(f"  HTTP:  {r2.status_code} | {'SERVING OK' if ok2 else 'NOT SERVING'}")
except Exception as e:
    print(f"  ERROR: {e}")

print()
print("=" * 65)
print(f"OVERALL: {'ALL PASS' if all_pass else 'SOME FAILURES - check above'}")
print("=" * 65)
