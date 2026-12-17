"""
Create a known-good H.264 test video using ffmpeg test sources
and serve it through the same /uploads static mount.
"""
import subprocess, os, imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TEST_OUT = r"D:\untra backup project\backend\uploads\processed\known_good_test.mp4"

print("=== Creating known-good H.264 test video ===")
cmd = [
    FFMPEG, "-y",
    "-f", "lavfi",
    "-i", "testsrc=size=640x360:rate=30",
    "-t", "5",
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    "-an",
    TEST_OUT
]

res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
print("Return code:", res.returncode)
if os.path.exists(TEST_OUT):
    print(f"Test video created: {os.path.getsize(TEST_OUT):,} bytes")
    print(f"URL: http://localhost:8000/uploads/processed/known_good_test.mp4")
else:
    print("FAILED to create test video")
    print(res.stderr[-500:])
