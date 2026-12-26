"""Batch resize images and convert them to WebP (or JPEG, PNG, AVIF) with Pillow.

Usage: python resize_images.py SRC DST [--max 1600] [--format webp] [--quality 80]
       [--lossless] [--keep-exif] [--workers 4] [--force] [--dry-run]
Exit code: 0 when every image worked, 1 when at least one failed.
"""
import argparse
import io
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import ExifTags, Image, ImageCms, ImageOps, ImageSequence

INPUT_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff", ".bmp", ".avif"}
FORMATS = {"webp": "WEBP", "jpeg": "JPEG", "png": "PNG", "avif": "AVIF"}
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))


def to_srgb(im: Image.Image) -> Image.Image:
    """Convert pixels from an embedded colour profile (Display P3, Adobe RGB) to plain sRGB."""
    icc = im.info.get("icc_profile")
    if not icc or im.mode not in ("RGB", "RGBA"):
        return im
    try:
        src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        out = ImageCms.profileToProfile(im, src, SRGB, outputMode=im.mode)
    except ImageCms.PyCMSError:
        return im  # unreadable profile: keep the pixels and embed the profile as it is
    out.info = {k: v for k, v in im.info.items() if k != "icc_profile"}
    return out


def normalise_mode(im: Image.Image, fmt: str) -> Image.Image:
    """Return an image in a mode the output format can store, without clipping or losing alpha."""
    if im.mode in ("I;16", "I;16B", "I;16L", "I", "F"):
        im = im.point(lambda v: v * (1 / 257)).convert("L")  # 16-bit grey: convert() alone clips to white
    has_alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    if fmt == "JPEG" and has_alpha:
        rgba = im.convert("RGBA")
        flat = Image.new("RGB", rgba.size, "white")  # JPEG has no alpha: flatten onto white
        flat.paste(rgba, mask=rgba.getchannel("A"))
        return flat
    if im.mode not in ("RGB", "RGBA", "L"):
        im = im.convert("RGBA" if has_alpha else "RGB")  # P, PA, LA, CMYK, 1, YCbCr
    return im


def clean_exif(im: Image.Image) -> Image.Exif:
    """EXIF without the orientation tag (pixels are already upright) and without GPS."""
    exif = im.getexif()
    exif.pop(ExifTags.Base.Orientation, None)
    exif.pop(ExifTags.IFD.GPSInfo, None)
    return exif


def convert(src: Path, dst: Path, max_side: int, fmt: str, quality: int, lossless: bool, keep_exif: bool) -> str:
    with Image.open(src) as im:
        frames = []
        upright = im.size[::-1] if im.getexif().get(ExifTags.Base.Orientation) in (5, 6, 7, 8) else im.size
        animated = getattr(im, "is_animated", False)
        for frame in ImageSequence.Iterator(im):  # one frame for photos, every frame for animations
            frame = normalise_mode(frame.copy() if animated else frame, fmt)  # before resizing: P uses NEAREST
            frame.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)  # keeps aspect, never enlarges
            frame = to_srgb(ImageOps.exif_transpose(frame))  # rotate the pixels the way the camera meant
            frames.append(frame)
            if fmt == "JPEG":
                break  # JPEG has no animation: first frame only
        first = frames[0]
        options = {"quality": quality}
        if lossless and fmt == "WEBP":
            options["lossless"] = True  # screenshots and diagrams: often smaller than lossy, no blur
        if first.info.get("icc_profile"):
            options["icc_profile"] = first.info["icc_profile"]  # WebP and JPEG drop it unless passed
        if keep_exif:
            options["exif"] = clean_exif(first)
        if len(frames) > 1:
            options |= {"save_all": True, "append_images": frames[1:], "loop": im.info.get("loop", 0),
                        "duration": [f.info.get("duration", 100) for f in frames]}
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(dst.name + ".part")
    try:
        first.save(part, fmt, **options)  # explicit format: the .part suffix means nothing to Pillow
        os.replace(part, dst)  # readers never see a half-written file
    finally:
        part.unlink(missing_ok=True)
    old_kb, new_kb = src.stat().st_size / 1024, dst.stat().st_size / 1024
    w, h = first.size
    return f"{upright[0]}x{upright[1]} -> {w}x{h}, {old_kb:,.1f} KB -> {new_kb:,.1f} KB"


def plan(src_dir: Path, dst_dir: Path, ext: str, force: bool) -> tuple[list[tuple[Path, Path]], int]:
    """Pair every input image with its output path. photo.jpg and photo.png would both become
    photo.webp, so the second one keeps its old extension in the name (photo-png.webp)."""
    jobs, taken, skipped = [], set(), 0
    for src in sorted(p for p in src_dir.rglob("*") if p.suffix.lower() in INPUT_TYPES and p.is_file()):
        rel = src.relative_to(src_dir).with_suffix(ext)
        if rel in taken:
            rel = rel.with_name(f"{src.stem}-{src.suffix[1:].lower()}{ext}")
        taken.add(rel)
        dst = dst_dir / rel
        if not force and dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
            skipped += 1  # already up to date
            continue
        jobs.append((src, dst))
    return jobs, skipped


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--max", type=int, default=1600, help="longest side in pixels (default 1600)")
    ap.add_argument("--format", choices=FORMATS, default="webp")
    ap.add_argument("--quality", type=int, default=80, help="1 to 100 (default 80)")
    ap.add_argument("--lossless", action="store_true", help="lossless WebP, for screenshots")
    ap.add_argument("--keep-exif", action="store_true", help="keep camera EXIF (GPS is always removed)")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--force", action="store_true", help="redo images that are already up to date")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.dst.resolve().is_relative_to(args.src.resolve()):
        ap.error("DST must not be inside SRC, or the next run resizes its own output")
    fmt, ext = FORMATS[args.format], "." + args.format.replace("jpeg", "jpg")
    jobs, skipped = plan(args.src, args.dst, ext, args.force)
    print(f"{len(jobs)} to convert, {skipped} already up to date")
    if args.dry_run:
        for src, dst in jobs:
            print(f"  {src} -> {dst}")
        return 0
    failed, started = 0, time.perf_counter()
    with ProcessPoolExecutor(args.workers) as pool:
        futures = [(src, pool.submit(convert, src, dst, args.max, fmt, args.quality, args.lossless, args.keep_exif))
                   for src, dst in jobs]
        for src, future in futures:
            try:
                print(f"ok    {src.relative_to(args.src)}: {future.result()}")
            except Exception as exc:  # one bad file must not stop the batch
                failed += 1
                print(f"FAIL  {src.relative_to(args.src)}: {type(exc).__name__}: {exc}", file=sys.stderr)
    print(f"{len(jobs) - failed} converted, {failed} failed in {time.perf_counter() - started:.1f} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
