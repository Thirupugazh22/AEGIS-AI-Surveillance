import requests

urls = [
    'http://localhost:8000/uploads/processed/c78de0b3-fe5e-43fc-bb45-b21fe7b8e3e7_processed.mp4',
    'http://localhost:8000/uploads/processed/known_good_test.mp4'
]

for url in urls:
    r = requests.get(url, headers={'Range': 'bytes=0-1023'}, stream=True)
    body = r.content
    is_mp4 = body[4:8] in [b'ftyp', b'moov', b'mdat', b'free', b'wide']
    print("URL:", url[-60:])
    print("  Status:", r.status_code)
    print("  Content-Type:", r.headers.get("Content-Type"))
    print("  Accept-Ranges:", r.headers.get("Accept-Ranges"))
    print("  Content-Length:", r.headers.get("Content-Length"))
    print("  First 8 bytes hex:", body[:8].hex(), "| MP4 box:", is_mp4)
    print()
