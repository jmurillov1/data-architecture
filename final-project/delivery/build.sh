#!/usr/bin/env bash
# Genera el Word y una vista previa en PDF para contar páginas. Las capturas que falten salen como pendientes.
# Las capturas van en delivery/screenshots/<nombre>.png
set -euo pipefail
cd "$(dirname "$0")"
python3 -I build.py
pandoc .docx.md --reference-doc=.reference.docx -o murillo_jordan_proyecto_final.docx
pandoc .html.md -s --embed-resources --css=preview.css -o .preview.html
wkhtmltopdf --quiet --enable-local-file-access -s A4 -T 18 -B 18 -L 18 -R 18 .preview.html preview.pdf
rm .docx.md .html.md .reference.docx .preview.html
pdfinfo preview.pdf | grep Pages
