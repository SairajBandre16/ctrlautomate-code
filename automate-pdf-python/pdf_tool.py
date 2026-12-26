#!/usr/bin/env python3
"""Merge, split, pick pages, extract text, stamp and lock PDFs with pypdf."""
import argparse
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError


def parse_pages(spec: str, page_count: int) -> list[int]:
    """Turn "1-3,5,8-" into zero-based indexes. Pages count from 1, like a PDF viewer."""
    pages = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            start_text, end_text = part.split("-", 1)
            start = int(start_text) if start_text else 1
            end = int(end_text) if end_text else page_count
        else:
            start = end = int(part)
        if not 1 <= start <= end <= page_count:
            raise ValueError(f"pages {part!r} are outside 1-{page_count}")
        pages.extend(range(start - 1, end))
    return pages


def open_pdf(path: Path, password: str | None = None) -> PdfReader:
    try:
        reader = PdfReader(path)
    except (PdfReadError, FileNotFoundError) as exc:
        sys.exit(f"Cannot open {path}: {exc}")
    if reader.is_encrypted and not reader.decrypt(password or ""):
        sys.exit(f"{path.name} is password protected. Pass the right --password.")
    return reader


def save(writer: PdfWriter, output: Path, password: str | None = None) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    writer.compress_identical_objects()  # drop duplicate fonts and images
    if password:
        # Encrypt last: compressing after this step breaks the file.
        # AES-256 needs the cryptography package: pip install "pypdf[crypto]"
        writer.encrypt(user_password=password, algorithm="AES-256")
    with open(output, "wb") as f:
        writer.write(f)
    count = len(writer.pages)
    size_kb = output.stat().st_size / 1024
    print(f"Wrote {output} ({count} page{'s' if count != 1 else ''}, {size_kb:.0f} KB)")


def merge(args) -> None:
    writer = PdfWriter()
    for path in args.inputs:
        reader = open_pdf(path, args.password)
        # Each file gets a bookmark named after it, so the merged PDF stays easy to navigate
        writer.append(reader, outline_item=None if args.no_bookmarks else path.stem)
    save(writer, args.output)


def split(args) -> None:
    reader = open_pdf(args.input, args.password)
    total = len(reader.pages)
    out_dir = args.out_dir or args.input.with_suffix("")
    for start in range(0, total, args.every):
        end = min(start + args.every, total)
        writer = PdfWriter()
        for index in range(start, end):
            writer.add_page(reader.pages[index])
        label = f"{start + 1}" if end - start == 1 else f"{start + 1}-{end}"
        save(writer, out_dir / f"{args.input.stem}_p{label}.pdf")


def pages(args) -> None:
    reader = open_pdf(args.input, args.password)
    writer = PdfWriter()
    for index in parse_pages(args.pages, len(reader.pages)):
        page = writer.add_page(reader.pages[index])
        if args.rotate:
            page.rotate(args.rotate)
    save(writer, args.output)


def text(args) -> None:
    reader = open_pdf(args.input, args.password)
    mode = "layout" if args.layout else "plain"
    chunks = []
    for number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text(extraction_mode=mode).strip()
        if not page_text:
            print(f"Page {number}: no text layer (scanned image?)", file=sys.stderr)
        chunks.append(f"--- page {number} ---\n{page_text}")
    result = "\n\n".join(chunks)
    if args.output:
        args.output.write_text(result, encoding="utf-8")
        print(f"Wrote {args.output} ({len(result)} characters)")
    else:
        print(result)


def stamp(args) -> None:
    stamp_page = open_pdf(args.stamp).pages[0]
    writer = PdfWriter(clone_from=open_pdf(args.input, args.password))
    for page in writer.pages:
        page.merge_page(stamp_page, over=not args.under)
    save(writer, args.output)


def lock(args) -> None:
    writer = PdfWriter(clone_from=open_pdf(args.input, args.password))
    save(writer, args.output, password=args.new_password)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--password", help="password for encrypted input files")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("merge", help="combine PDFs in the order given")
    p.add_argument("output", type=Path)
    p.add_argument("inputs", type=Path, nargs="+")
    p.add_argument("--no-bookmarks", action="store_true")
    p.set_defaults(func=merge)

    p = sub.add_parser("split", help="split into files of N pages")
    p.add_argument("input", type=Path)
    p.add_argument("--every", type=int, default=1)
    p.add_argument("--out-dir", type=Path)
    p.set_defaults(func=split)

    p = sub.add_parser("pages", help='keep, reorder or rotate pages, e.g. "3,1-2,5-"')
    p.add_argument("input", type=Path)
    p.add_argument("pages")
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--rotate", type=int, choices=[90, 180, 270])
    p.set_defaults(func=pages)

    p = sub.add_parser("text", help="extract text from every page")
    p.add_argument("input", type=Path)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--layout", action="store_true", help="keep columns and spacing")
    p.set_defaults(func=text)

    p = sub.add_parser("stamp", help="put the first page of another PDF on every page")
    p.add_argument("input", type=Path)
    p.add_argument("stamp", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True)
    p.add_argument("--under", action="store_true", help="place it behind the content")
    p.set_defaults(func=stamp)

    p = sub.add_parser("lock", help="encrypt with a password (AES-256)")
    p.add_argument("input", type=Path)
    p.add_argument("new_password")
    p.add_argument("-o", "--output", type=Path, required=True)
    p.set_defaults(func=lock)

    args = parser.parse_args()
    try:
        args.func(args)
    except ValueError as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
