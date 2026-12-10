# ============================================================
# create_source.ps1 · versión para Windows (PowerShell) de create_source.sh.
# Crea y llena el SISTEMA DE VENTAS simulado (contenedor source_db).
#
# Qué hace, en orden (igual que create_source.sh):
#   1. Espera a que el contenedor source_db acepte conexiones.
#   2. Ejecuta source_system/01_schema.sql dentro de source_db: crea las 7 tablas vacías
#      (borra las anteriores si existían).
#   3. Ejecuta source_system/02_data.sql: carga las filas (1 878 facturas, 4 708 líneas…).
#   4. Cuenta las filas de cada tabla y muestra una factura de ejemplo.
#
# Se puede repetir: deja la fuente siempre en el mismo estado.
# Uso, desde la carpeta del proyecto:  .\create_source.ps1
# Si Windows bloquea los scripts:       pwsh -ExecutionPolicy Bypass -File .\create_source.ps1
# ============================================================
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8   # que se vean bien las tildes que devuelve psql

$PsqlArgs = @('compose', 'exec', '-T', '-e', 'PGOPTIONS=-cclient_min_messages=warning', 'source_db',
              'psql', '-U', 'ventas', '-d', 'ventas', '-q', '-P', 'pager=off', '-v', 'ON_ERROR_STOP=1')

function Invoke-Psql {
    param([string[]]$Extra)
    & docker @PsqlArgs @Extra
    if ($LASTEXITCODE -ne 0) { throw "psql terminó con error (código $LASTEXITCODE)." }
}

# Copia un .sql al contenedor sin finales de línea de Windows y lo ejecuta con psql -f.
# Quitar los \r es lo mismo que hace «tr -d '\r'» en create_source.sh: sin esto los valores
# de los bloques COPY quedarían con un carácter invisible al final («Sierra\r»).
function Invoke-SqlFile {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { throw "Falta $Path (paso 5 de la guía)" }
    $text = [System.IO.File]::ReadAllText((Resolve-Path -LiteralPath $Path)) -replace "`r", ''
    $tmp  = [System.IO.Path]::GetTempFileName()
    try {
        [System.IO.File]::WriteAllText($tmp, $text, (New-Object System.Text.UTF8Encoding $false))
        & docker compose cp $tmp 'source_db:/tmp/carga.sql' *> $null
        if ($LASTEXITCODE -ne 0) { throw "No se pudo copiar $Path al contenedor source_db." }
        Invoke-Psql @('-f', '/tmp/carga.sql')
    } finally {
        Remove-Item -LiteralPath $tmp -ErrorAction SilentlyContinue
    }
}

Write-Host "== Creando el sistema de ventas simulado (contenedor source_db)"
Write-Host "1. Esperando a que source_db acepte conexiones…"
$listo = $false
for ($i = 0; $i -lt 30; $i++) {
    & docker compose exec -T source_db pg_isready -U ventas *> $null
    if ($LASTEXITCODE -eq 0) { $listo = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $listo) {
    Write-Host "source_db no responde. ¿Ejecutó docker compose up -d? Mire: docker compose ps"
    exit 1
}

Write-Host "2. Creando las tablas (source_system/01_schema.sql)"
Invoke-SqlFile 'source_system/01_schema.sql'

Write-Host "3. Cargando los datos (source_system/02_data.sql)"
Invoke-SqlFile 'source_system/02_data.sql'

Write-Host "4. Lo que quedó en el sistema de ventas:"
Invoke-Psql @('-c', "SELECT 'sucursal_fuente' AS tabla, count(*) AS filas FROM sucursal_fuente UNION ALL SELECT 'cliente_fuente', count(*) FROM cliente_fuente UNION ALL SELECT 'producto', count(*) FROM producto UNION ALL SELECT 'factura', count(*) FROM factura UNION ALL SELECT 'factura_linea', count(*) FROM factura_linea UNION ALL SELECT 'factura_promocion', count(*) FROM factura_promocion UNION ALL SELECT 'cambio_region', count(*) FROM cambio_region;")
Write-Host "Una factura de ejemplo, la 1004 (cabecera y sus 4 líneas):"
Invoke-Psql @('-c', 'SELECT factura_id, fecha, sucursal_id, cliente_id, total FROM factura WHERE factura_id = 1004;')
Invoke-Psql @('-c', 'SELECT factura_id, linea, producto_id, cantidad, importe FROM factura_linea WHERE factura_id = 1004 ORDER BY linea;')
Write-Host "Listo. Véalo en http://localhost:18082 (pgweb del sistema de ventas)."
Write-Host "El almacén (http://localhost:18081) sigue vacío hasta la ingesta: .\run.ps1 etl"
