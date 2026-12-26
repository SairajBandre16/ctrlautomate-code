from pypdf import PdfReader, PdfWriter

reader = PdfReader("report.pdf")
for number, page in enumerate(reader.pages, start=1):
    writer = PdfWriter()
    writer.add_page(page)
    with open(f"report_page{number}.pdf", "wb") as f:
        writer.write(f)
