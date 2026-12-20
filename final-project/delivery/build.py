"""Prepara las dos variantes del informe (Word y vista previa) y la plantilla de estilos de Word."""
import io
import re
import subprocess
import zipfile
from pathlib import Path

PAGE_BREAK = {
    'docx': '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```',
    'html': '<div style="page-break-after: always"></div>',
}
missing = []


def capture(match: re.Match) -> str:
    name, caption = match.group(1), match.group(2)
    if Path(f'screenshots/{name}.png').exists():
        width = 13 if name in ('checks', 'red') else 15  # las de verificación, más angostas para no partir la página
        return f'![](screenshots/{name}.png){{width={width}cm}}\n\n*{caption}*'
    missing.append(name)
    return f'> **CAPTURA PENDIENTE** (`screenshots/{name}.png`)\n\n*{caption}*'


source = Path('report.md').read_text('utf-8').replace('{{hefesto}}', Path('hefesto.md').read_text('utf-8'))
text = re.sub(r'\{\{capture:(\w+)\|(.*?)\}\}', capture, source)
for kind, page_break in PAGE_BREAK.items():
    Path(f'.{kind}.md').write_text(text.replace('{{pagebreak}}', page_break), 'utf-8')

# Plantilla de Word: la de pandoc con letra de 10 pt y márgenes de 1,8 cm en A4.
default = subprocess.run(['pandoc', '--print-default-data-file', 'reference.docx'], check=True,
                         capture_output=True).stdout
page = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1020" w:right="1020" w:bottom="1020" w:left="1020" w:header="500" w:footer="500" '
        'w:gutter="0"/></w:sectPr>')
with zipfile.ZipFile(io.BytesIO(default)) as source, zipfile.ZipFile('.reference.docx', 'w') as target:
    for item in source.infolist():
        data = source.read(item.filename)
        if item.filename == 'word/styles.xml':
            data = re.sub(rb'(<w:docDefaults>.*?)<w:sz w:val="\d+"\s*/>\s*<w:szCs w:val="\d+"\s*/>',
                          rb'\1<w:sz w:val="20"/><w:szCs w:val="20"/>', data, count=1, flags=re.S)
        if item.filename == 'word/document.xml':
            data = re.sub(rb'<w:sectPr\s*/>|<w:sectPr[ >].*?</w:sectPr>', page.encode(), data, flags=re.S)
        target.writestr(item, data)
print('capturas pendientes:', ', '.join(missing) or 'ninguna')
