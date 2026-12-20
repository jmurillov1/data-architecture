"""Prepara las dos variantes del informe (Word y vista previa) y la plantilla de estilos de Word."""
import io
import re
import subprocess
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

PAGE_BREAK = {
    'docx': '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```',
    'html': '<div style="page-break-after: always"></div>',
}
missing = []


def shot(match: re.Match) -> str:
    """Todas las capturas con la misma letra: el ancho en la página sale del ancho del PNG."""
    pixels = int.from_bytes(Path(match.group(1)).read_bytes()[16:20], 'big')
    return f'::: {{.shot}}\n![]({match.group(1)}){{width={min(pixels * 0.0121, 17):.1f}cm}}\n:::'



def word_box(match: re.Match) -> str:
    """Word no toma la clase .box: el recuadro se escribe como un párrafo con borde."""
    runs = []
    for part in re.split(r'(\*\*.*?\*\*|`.*?`)', match.group(1).strip()):
        style = '<w:rPr><w:b/></w:rPr>' if part.startswith('**') else ''
        if part.startswith('`'):
            style = '<w:rPr><w:rStyle w:val="VerbatimChar"/></w:rPr>'
        if part:
            runs.append(f'<w:r>{style}<w:t xml:space="preserve">{escape(part.strip("*`"))}</w:t></w:r>')
    edges = ''.join(f'<w:{side} w:val="single" w:sz="12" w:space="6" w:color="333333"/>'
                    for side in ('top', 'left', 'bottom', 'right'))
    return f'```{{=openxml}}\n<w:p><w:pPr><w:pBdr>{edges}</w:pBdr></w:pPr>{"".join(runs)}</w:p>\n```'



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
    # {{pagebreak-pdf}} solo vale en el PDF: en Word ese salto añade una página.
    page = text.replace('{{pagebreak-pdf}}', page_break if kind == 'html' else '')
    page = page.replace('{{pagebreak}}', page_break)
    if kind == 'html':  # marco para las capturas; Word no lo necesita
        page = re.sub(r'^!\[\]\((screenshots/.*?)\)\{.*?\}$', shot, page, flags=re.M)
    if kind == 'docx':
        page = re.sub(r'^::: \{\.box\}\n(.*?)^:::$', word_box, page, flags=re.S | re.M)
    Path(f'.{kind}.md').write_text(page, 'utf-8')

# Plantilla de Word: la de pandoc con letra de 10 pt, márgenes de 1,5 cm en A4 y poco espacio entre párrafos.
default = subprocess.run(['pandoc', '--print-default-data-file', 'reference.docx'], check=True,
                         capture_output=True).stdout
page = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="850" w:right="850" w:bottom="850" w:left="850" w:header="500" w:footer="500" '
        'w:gutter="0"/></w:sectPr>')
with zipfile.ZipFile(io.BytesIO(default)) as source, zipfile.ZipFile('.reference.docx', 'w') as target:
    for item in source.infolist():
        data = source.read(item.filename)
        if item.filename == 'word/styles.xml':
            data = re.sub(rb'(<w:docDefaults>.*?)<w:sz w:val="\d+"\s*/>\s*<w:szCs w:val="\d+"\s*/>',
                          rb'\1<w:sz w:val="20"/><w:szCs w:val="20"/>', data, count=1, flags=re.S)
            # Sin esto Word deja tanto aire entre párrafos que las secciones pasan de página.
            data = re.sub(rb'w:(before|after)="(\d+)"',
                          lambda m: b'w:%s="%d"' % (m.group(1), min(int(m.group(2)), 80)), data)
        if item.filename == 'word/document.xml':
            data = re.sub(rb'<w:sectPr\s*/>|<w:sectPr[ >].*?</w:sectPr>', page.encode(), data, flags=re.S)
        target.writestr(item, data)
print('capturas pendientes:', ', '.join(missing) or 'ninguna')
