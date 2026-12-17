"""
Transcode all existing processed videos to H.264 + faststart for browser compatibility.
"""
import subprocess, os, imageio_ffmpeg
from pathlib import Path

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PROCESSED_DIR = Path(r"D:\untra backup project\backend\uploads\processed")

def get_codec(path):
    cmd = [FFMPEG, "-i", str(path)]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    stderr = res.stderr
    if "Video:" in stderr:
        # Extract codec
        idx = stderr.find("Video:")
        line = stderr[idx:idx+200]
        return line
    return "UNKNOWN"

def transcode_to_h264(src):
    tmp = str(src) + ".tmp_h264.mp4"
    cmd = [
        FFMPEG, "-y", "-i", str(src),
        "-vcodec", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "23",
        "-movflags", "+faststart",
        "-an",
        tmp
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 10000:
        os.replace(tmp, str(src))
        return True, os.path.getsize(src)
    else:
        if os.path.exists(tmp):
            os.remove(tmp)
        return False, res.stderr[-500:]

print(f"Processing directory: {PROCESSED_DIR}\n")
mp4_files = list(PROCESSED_DIR.glob("*_processed.mp4"))
print(f"Found {len(mp4_files)} processed MP4 files\n")

for mp4 in sorted(mp4_files):
    codec_info = get_codec(mp4)
    needs_transcode = "mpeg4" in codec_info.lower() or "mp4v" in codec_info.lower()
    is_h264 = "h264" in codec_info.lower() or "avc1" in codec_info.lower()
    
    print(f"File: {mp4.name}")
    print(f"  Size: {mp4.stat().st_size:,} bytes")
    print(f"  Codec: {codec_info[:120].strip()}")
    
    if needs_transcode:
        print(f"  -> NEEDS TRANSCODE (browser-incompatible codec)")
        ok, result = transcode_to_h264(mp4)
        if ok:
            print(f"  -> TRANSCODED OK. New size: {result:,} bytes")
        else:
            print(f"  -> TRANSCODE FAILED: {result}")
    elif is_h264:
        print(f"  -> Already H.264, skipping")
    else:
        print(f"  -> Unknown codec, attempting transcode")
        ok, result = transcode_to_h264(mp4)
        if ok:
            print(f"  -> TRANSCODED OK. New size: {result:,} bytes")
        else:
            print(f"  -> TRANSCODE FAILED: {result}")
    print()

print("Done.")
