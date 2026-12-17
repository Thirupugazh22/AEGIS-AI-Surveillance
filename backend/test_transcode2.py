import subprocess, os, imageio_ffmpeg

VIDEO = r"D:\untra backup project\backend\uploads\processed\c78de0b3-fe5e-43fc-bb45-b21fe7b8e3e7_processed.mp4"
h264_path = VIDEO + ".h264.mp4"

print(f"Input: {VIDEO}")
print(f"Temp output: {h264_path}")

ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
print(f"FFmpeg: {ffmpeg_exe}")

# Replicate EXACTLY the code in video_processor.py
cmd = [
    ffmpeg_exe, "-y", "-i", VIDEO,
    "-vcodec", "libx264", "-pix_fmt", "yuv420p",
    "-preset", "fast", "-crf", "23", h264_path
]

print("\nRunning exact command from video_processor.py...")
res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
print("Return code:", res.returncode)
print("Stderr (last 500 chars):", res.stderr[-500:])

print(f"\nh264 file exists: {os.path.exists(h264_path)}")
if os.path.exists(h264_path):
    print(f"h264 file size: {os.path.getsize(h264_path):,} bytes")

print(f"\nCondition check:")
print(f"  returncode == 0: {res.returncode == 0}")
print(f"  h264 exists: {os.path.exists(h264_path)}")
if os.path.exists(h264_path):
    print(f"  h264 size > 0: {os.path.getsize(h264_path) > 0}")
    print(f"  ALL TRUE -> os.replace would execute")
