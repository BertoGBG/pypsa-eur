"""
Build endogenous_land_transport_method.pdf from the Markdown document: Markdown -> HTML (python-markdown) -> PDF
(headless Google Chrome), the route used for the earlier method PDFs (perennialisation, bioliquids).
Usage: /opt/anaconda3/bin/python build_method_pdf.py
"""
import subprocess
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
SRC = HERE / "endogenous_land_transport_method.md"
HTML = HERE / "endogenous_land_transport_method.html"
PDF = HERE / "endogenous_land_transport_method.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 9.6pt; line-height: 1.42; color: #1a1a1a; }
h1 { font-size: 17pt; margin: 0 0 6pt 0; }
h2 { font-size: 12.5pt; margin: 16pt 0 5pt 0; border-bottom: 1px solid #ccc; padding-bottom: 2pt; }
h3 { font-size: 10.6pt; margin: 11pt 0 4pt 0; }
p, li { margin: 3pt 0; }
table { border-collapse: collapse; margin: 6pt 0 8pt 0; font-size: 8.4pt; width: 100%; page-break-inside: avoid; }
th, td { border: 1px solid #c8c8c8; padding: 2.5pt 4pt; vertical-align: top; text-align: left; }
th { background: #f0f0ec; }
code { font-family: Menlo, monospace; font-size: 8.2pt; background: #f4f4f1; padding: 0 2px; }
pre { background: #f6f6f3; border: 1px solid #e0e0dc; padding: 5pt 7pt; font-size: 7.9pt; line-height: 1.35;
      white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
img { max-width: 100%; display: block; margin: 8pt auto 2pt auto; }
p:has(> img) { page-break-inside: avoid; }
em { color: #333; }
"""

body = markdown.markdown(SRC.read_text(), extensions=["tables", "fenced_code"])
HTML.write_text(f"<!doctype html><html><head><meta charset='utf-8'><title>Endogenous land transport</title>"
                f"<style>{CSS}</style></head><body>{body}</body></html>")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, capture_output=True)
HTML.unlink()
print("wrote", PDF)
