#!/usr/bin/env bash
# Genera el PDF de entrega (diseño en preview.css) y una copia editable en Word. Las capturas que falten salen como pendientes.
# Las capturas van en delivery/screenshots/<nombre>.png
set -euo pipefail
cd "$(dirname "$0")"
python3 -I build.py
pandoc .docx.md --reference-doc=.reference.docx -o murillo_jordan_proyecto_final.docx
pandoc .html.md -s --embed-resources --css=preview.css -o .preview.html
wkhtmltopdf --quiet --enable-local-file-access --disable-smart-shrinking -s A4 -T 13 -B 15 -L 16 -R 16 \
  --footer-font-name Carlito --footer-font-size 8 --footer-spacing 5 \
  --footer-left 'Jordan Murillo · Fundamentos de Arquitectura de Datos' --footer-right '[page]' \
  .preview.html murillo_jordan_proyecto_final.pdf
rm .docx.md .html.md .reference.docx .preview.html
pdfinfo murillo_jordan_proyecto_final.pdf | grep Pages
