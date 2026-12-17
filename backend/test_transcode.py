import subprocess, os

FFMPEG = r"D:\untra backup project\backend\venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
VIDEO = r"D:\untra backup project\backend\uploads\processed\c78de0b3-fe5e-43fc-bb45-b21fe7b8e3e7_processed.mp4"
H264_OUT = r"D:\untra backup project\backend\uploads\processed\c78de0b3-fe5e-43fc-bb45-b21fe7b8e3e7_processed.h264.mp4"

print("=== Testing H.264 transcode manually ===")
print(f"Input size: {os.path.getsize(VIDEO):,} bytes")

cmd = [
    FFMPEG, "-y", "-i", VIDEO,
    "-vcodec", "libx264",
    "-pix_fmt", "yuv420p",
    "-preset", "fast",
    "-crf", "23",
    "-movflags", "+faststart",
    "-an",
    H264_OUT
]

print("Running:", " ".join(cmd))
res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
print("\nSTDOUT:", res.stdout[:2000])
print("\nSTDERR:", res.stderr[:3000])
print("\nReturn code:", res.returncode)

if res.returncode == 0 and os.path.exists(H264_OUT):
    print(f"\nH.264 output size: {os.path.getsize(H264_OUT):,} bytes")
    print("SUCCESS - verifying codec of output...")
    
    # Verify the output
    cmd2 = [FFMPEG, "-i", H264_OUT]
    res2 = subprocess.run(cmd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    print(res2.stderr[res2.stderr.find("Stream"):res2.stderr.find("Stream")+300])
else:
    print("FAILED or output file missing")
