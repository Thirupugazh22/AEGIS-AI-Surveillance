import subprocess, os

FFMPEG = r"D:\untra backup project\backend\venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
VIDEO = r"D:\untra backup project\backend\uploads\processed\c78de0b3-fe5e-43fc-bb45-b21fe7b8e3e7_processed.mp4"

print(f"File size: {os.path.getsize(VIDEO):,} bytes\n")

# Get detailed info using ffmpeg -i (stderr has all the info)
cmd = [FFMPEG, "-i", VIDEO]
res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
print("=== ffmpeg -i output ===")
print(res.stderr)

# Try to decode 5 frames and report any errors
print("\n=== Decode test (5 frames) ===")
cmd2 = [FFMPEG, "-v", "error", "-i", VIDEO, "-map", "0:v:0", "-frames:v", "5", "-f", "null", "NUL"]
res2 = subprocess.run(cmd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
print("STDOUT:", res2.stdout)
print("STDERR:", res2.stderr)
print("Return code:", res2.returncode)
