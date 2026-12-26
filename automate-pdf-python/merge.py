from pypdf import PdfWriter

files = ["cover-letter.pdf", "report.pdf", "appendix.pdf"]

writer = PdfWriter()
for path in files:
    writer.append(path, outline_item=path.removesuffix(".pdf"))

with open("merged.pdf", "wb") as f:
    writer.write(f)
