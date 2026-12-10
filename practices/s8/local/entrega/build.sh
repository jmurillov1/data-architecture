#!/usr/bin/env bash
# Genera Murillo_Jordan_S8.pdf. Las capturas que falten salen marcadas como pendientes.
set -euo pipefail
cd "$(dirname "$0")"
python3 -I - <<'PY'
import os, re
s = open('Murillo_Jordan_S8.md', encoding='utf-8').read()
missing = []
def sub(m):
    if os.path.exists(m.group(2)): return m.group(0)
    missing.append(os.path.basename(m.group(2)))
    return f'> **CAPTURA PENDIENTE** `{os.path.basename(m.group(2))}`: {m.group(1)}'
open('.build.md', 'w', encoding='utf-8').write(re.sub(r'!\[(.*?)\]\((.*?\.png)\)', sub, s))
print('capturas pendientes:', ', '.join(missing) or 'ninguna')
PY
printf '<style>img{max-width:100%%;max-height:420px} pre{font-size:10px;white-space:pre-wrap}</style>' > .style.html
pandoc .build.md -s -H .style.html -o Murillo_Jordan_S8.pdf --pdf-engine=wkhtmltopdf --pdf-engine-opt=--enable-local-file-access >/dev/null 2>&1
rm .build.md .style.html
