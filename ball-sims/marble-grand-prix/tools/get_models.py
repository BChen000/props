"""Downloads the Real-ESRGAN x4 models (ncnn format) used by girl_upscale.py into ../models/.

Source: the realesrgan-ncnn-vulkan v0.2.5.0 release of xinntao/Real-ESRGAN (BSD-3-Clause). Pinned by SHA-256.
"""
import hashlib
import io
import os
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.environ.get("MGP_MODELS", os.path.join(HERE, "..", "models"))
URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip"
SHA256 = "e5aa6eb131234b87c0c51f82b89390f5e3e642b7b70f2b9bbe95b6a285a40c96"
WANT = ("realesrgan-x4plus.param", "realesrgan-x4plus.bin")

if __name__ == "__main__":
    if all(os.path.exists(os.path.join(DEST, w)) for w in WANT):
        print("models ok:", DEST)
        raise SystemExit
    data = urllib.request.urlopen(URL, timeout=300).read()
    got = hashlib.sha256(data).hexdigest()
    if got != SHA256:
        raise SystemExit(f"checksum mismatch: {got}")
    os.makedirs(DEST, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if os.path.basename(n) in WANT:
                with open(os.path.join(DEST, os.path.basename(n)), "wb") as f:
                    f.write(z.read(n))
    print("models ->", DEST)
