"""Isolated build worker. Native text and scan pixels stay local and out of server logs."""

import base64
import hashlib
import io
import json
import logging
import os
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path


def crops(page, boxes, dpi):
    width, height = page.get_size()
    scale = dpi / 72
    if not 0 < max(width, height) * scale <= 4096:
        raise ValueError("Unsupported page dimensions")
    bitmap = page.render(scale=scale)
    try:
        image = bitmap.to_pil()
        for box in boxes:
            left, top, right, bottom = box
            if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
                raise ValueError("Invalid OCR region")
            with image.crop(box) as region:
                data = io.BytesIO()
                region.save(data, "PNG")
                yield hashlib.sha256(region.tobytes()).hexdigest(), base64.b64encode(data.getvalue())
    finally:
        bitmap.close()


def read_scans(request):
    import pypdfium2

    images = []
    sources = {s["source"]: s["path"] for s in request["sources"]}
    for scan in request["scans"]:
        with pypdfium2.PdfDocument(sources[scan["source"]]) as document:
            page = document[scan["page"] - 1]
            try:
                images.extend(crops(page, scan["boxes"], request["dpi"]))
            finally:
                page.close()
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    worker = Path(__file__).with_name("policy_ocr.ps1")
    result = subprocess.run(
        [str(shell), "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(worker)],
        input=b"".join(image + b"\n" for _, image in images),
        capture_output=True,
        timeout=180,
        check=True,
    )
    lines = result.stdout.splitlines()
    if len(lines) != len(images):
        raise ValueError("Missing OCR result")
    return [[checksum, json.loads(line)] for (checksum, _), line in zip(images, lines)]


def read_native(sources):
    from pypdf import PdfReader

    for source in sources:
        with open(source["path"], "rb") as handle:
            reader = PdfReader(handle)
            if len(reader.pages) != source["count"]:
                raise ValueError("Reader pagination differs")
            for number in source["indexed"]:
                yield [source["source"], number, reader.pages[number - 1].extract_text()]


def main():
    logging.disable(logging.CRITICAL)
    request = json.load(sys.stdin)
    if any(version(name) != expected for name, expected in request["packages"].items()):
        raise ValueError("Unexpected reader version")
    scans = read_scans(request)
    json.dump(
        {"ocr": scans, "native": list(read_native(request["sources"]))}, sys.stdout, ensure_ascii=True
    )


if __name__ == "__main__":
    main()
