# ============================================================
# run.ps1 · versión para Windows (PowerShell) de run.sh: los mismos comandos, con el mismo nombre.
#
# Cada comando es un atajo de algo que también se puede hacer a mano:
#   - los ejercicios ejecutan un archivo de exercises/ con psql dentro del contenedor warehouse;
#   - etl y scd-airflow disparan un DAG (como el botón Trigger de Airflow) y muestran su avance;
#   - links y airflow-password ayudan a abrir las interfaces.
# Uso: .\run.ps1 <comando>      La lista completa: .\run.ps1 help
# ============================================================
Set-Location -LiteralPath $PSScriptRoot
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8   # tildes y símbolos (✗, →) de psql y Python
$OutputEncoding = [System.Text.Encoding]::UTF8

$Command = if ($args.Count -ge 1) { [string]$args[0] } else { 'help' }
$Arg2    = if ($args.Count -ge 2) { [string]$args[1] } else { $null }

# psql dentro del contenedor del almacén (-T: sin terminal interactiva; ON_ERROR_STOP: se detiene en el primer error)
$PsqlArgs = @('compose', 'exec', '-T', '-e', 'PGOPTIONS=-cclient_min_messages=warning', 'warehouse',
              'psql', '-U', 'almacen', '-d', 'almacen', '-q', '-P', 'pager=off', '-v', 'ON_ERROR_STOP=1')
function Invoke-Psql    { & docker @PsqlArgs @args }
# la línea de comandos de Airflow, dentro de su contenedor
function Invoke-Airflow { & docker compose exec -T airflow airflow @args }

# Windows PowerShell 5.1 (y pwsh antes de 7.3) quita las comillas dobles de los argumentos que recibe
# docker; hay que escaparlas para que el JSON de -c llegue intacto.
function Format-NativeArg([string]$s) {
    if ($PSVersionTable.PSVersion -lt [version]'7.3' -or $PSNativeCommandArgumentPassing -eq 'Legacy') {
        return ($s -replace '"', '\"')
    }
    return $s
}

# Los ejercicios trabajan sobre los datos ya ingeridos (esquema staging del almacén).
function Assert-Ingestion {
    $r = Invoke-Psql -tAc "SELECT to_regclass('staging.factura') IS NOT NULL" 2>$null
    if ("$r".Trim() -eq 't') { return }
    Write-Host "Todavía no hay datos en el almacén. Primero:"
    Write-Host "  .\create_source.ps1   (paso 8: crea el sistema de ventas)"
    Write-Host "  .\run.ps1 etl         (paso 11: la ingesta)"
    exit 1
}

function Invoke-Exercise([string]$name) {
    if (-not (Test-Path -LiteralPath "exercises/$name.sql")) {
        Write-Host "Falta exercises/$name.sql: créelo con la guía paso a paso (pasos 12 a 17)."
        return
    }
    Invoke-Psql -f "/exercises/$name.sql"
}

# Dispara un DAG (como el botón Trigger de la interfaz), espera a que termine y muestra sus líneas «S7 |».
#   airflow dags trigger <dag_id>   crea una ejecución (DagRun) del DAG
#     -c '<json>'                   la configuración de esa ejecución: llega a las tareas como params
#     -r <run_id>                   el nombre de la ejecución; lo usamos después para leer sus logs
function Invoke-Dag([string]$dag, [string]$conf) {
    $runId = 'manual__' + (Get-Date -Format 'yyyyMMddHHmmssfffffff')
    # Si acaba de guardar una versión nueva del DAG, espera a que Airflow la haya leído.
    $waited = & docker compose exec -T airflow python /opt/airflow/tools/wait_for_dag.py $dag 2>$null
    $ok = $LASTEXITCODE
    $waited | Where-Object { "$_".StartsWith('S7 |') } | ForEach-Object { Write-Host $_ }
    if ($ok -ne 0) { return }
    Invoke-Airflow dags trigger $dag -c (Format-NativeArg $conf) -r $runId *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "No se pudo disparar $dag. ¿Ya terminó de arrancar Airflow (1-2 min)? Compruebe con .\run.ps1 dags"
        return
    }
    Write-Host "   Véalo en Airflow: http://localhost:18080/dags/$dag/runs/$runId"
    & docker compose exec -T airflow python /opt/airflow/tools/wait_and_show.py $dag $runId 2>$null
}

# Pausa para predecir antes de ver la salida. $env:NO_PAUSE = '1' la desactiva (para comprobar la instalación).
function Wait-Prediction {
    if ($env:NO_PAUSE -ne '1') {
        Write-Host ''
        [void](Read-Host '>> Escriba su predicción (en el chat de la clase o en un papel), con «porque…», y presione Enter para ver la salida real')
        Write-Host ''
    }
}

function Invoke-PredictAndReveal([string]$name) { Invoke-Exercise "${name}_predict"; Wait-Prediction; Invoke-Exercise "${name}_reveal" }

switch ($Command) {
    'links' {
        Write-Host "Airflow (el orquestador)          http://localhost:18080   usuario admin · contraseña: .\run.ps1 airflow-password"
        Write-Host "pgweb · almacén (warehouse)       http://localhost:18081"
        Write-Host "pgweb · sistema de ventas (source) http://localhost:18082"
        Write-Host ''
        & docker compose ps --format '{{.Service}}\t{{.State}} {{.Health}}'
    }
    'airflow-password' {
        # Airflow standalone genera la contraseña de «admin» al arrancar y la guarda en este archivo
        $pw = & docker compose exec -T airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated 2>$null
        if (-not $pw) { Write-Host "Airflow aún no termina de arrancar (1-2 min). Repita en un momento."; exit 1 }
        Write-Host "Usuario y contraseña de Airflow: $pw"
        Write-Host "Entre en http://localhost:18080"
    }
    'dags' {
        $listed = Invoke-Airflow dags list 2>&1 | ForEach-Object { "$_" }
        if ($listed -match 'sales_star_etl|branch_region_scd') { $listed | Where-Object { $_ -match 'dag_id|sales_star_etl|branch_region_scd' } }
        elseif ($listed -match 'No data found') { Write-Host "Airflow está listo pero todavía no leyó ningún DAG de airflow/dags/. Espere 10 segundos y repita." }
        else { Write-Host "Airflow aún no termina de arrancar (1-2 min). Repita en un momento." }
    }
    'etl' {
        $seconds = if ($Arg2) { $Arg2 } else { '2' }
        Write-Host "== DAG sales_star_etl (con las tareas que tenga su versión del archivo: extract, transform, load)"
        Write-Host "   Abra http://localhost:18081 (pgweb del almacén) y refresque mientras corre."
        Invoke-Dag 'sales_star_etl' "{`"seconds_per_month`":$seconds}"
    }
    'grain'     { Assert-Ingestion; Invoke-PredictAndReveal 'grain' }
    'scd'       { Assert-Ingestion; Invoke-PredictAndReveal 'scd' }
    'scd-airflow' {
        Assert-Ingestion
        Write-Host "== El cambio de región en Airflow (DAG branch_region_scd), como tipo 1 y como tipo 2"
        Write-Host "PREDIGA: ¿cuánto vende Sierra en 2025 con cada tipo? ¿termina en verde?"; Wait-Prediction
        Write-Host "-- tipo 1"; Invoke-Dag 'branch_region_scd' '{"scd_type":1}'
        Write-Host ''; Write-Host "-- tipo 2"; Invoke-Dag 'branch_region_scd' '{"scd_type":2}'
    }
    'questions' { Assert-Ingestion; Invoke-Exercise 'business_questions' }
    'red-demo' {   # control de calidad en rojo: rompe el grano en staging y vuelve a ejecutar solo la tarea load
        Assert-Ingestion
        $star = Invoke-Psql -tAc "SELECT to_regclass('public.hecho_ventas') IS NOT NULL"
        if ("$star".Trim() -ne 't') { Write-Host "Todavía no hay estrella publicada: termine el paso 16 (la tarea load) y ejecute .\run.ps1 etl"; exit 1 }
        Write-Host "== Un control de calidad en rojo (después de .\run.ps1 etl)"
        Write-Host "   1. Se duplica la línea 1 de la factura 1004 en staging.hecho_ventas"
        Invoke-Psql -c "INSERT INTO staging.hecho_ventas SELECT * FROM staging.hecho_ventas WHERE factura_id = 1004 AND linea = 1;"
        if ($LASTEXITCODE -ne 0) { Write-Host "No existe staging.hecho_ventas: ejecute primero .\run.ps1 etl"; exit 1 }
        Write-Host "   2. Clear de la tarea load en la última ejecución (igual que el botón Clear de la interfaz)"
        $runs  = @(Invoke-Airflow dags list-runs sales_star_etl -o plain 2>$null)
        $runId = if ($runs.Count -ge 2) { ("$($runs[1])".Trim() -split '\s+')[1] } else { '' }   # = awk 'NR==2{print $2}'
        Invoke-Airflow tasks clear sales_star_etl -t '^load$' -y *> $null
        Write-Host "   Véalo en Airflow: http://localhost:18080/dags/sales_star_etl/runs/$runId"
        Write-Host "PREDIGA: ¿verde o rojo? ¿cuántas filas quedan en public.hecho_ventas?"; Wait-Prediction
        Start-Sleep -Seconds 3
        & docker compose exec -T airflow python /opt/airflow/tools/wait_and_show.py sales_star_etl $runId load 2>$null
        $n = Invoke-Psql -tAc 'SELECT count(*) FROM public.hecho_ventas'
        Write-Host "public.hecho_ventas sigue con $("$n".Trim()) filas: la gerencia no vio una cifra mala."
        Write-Host "Para dejarlo como estaba: .\run.ps1 etl"
    }
    'compare'   { Invoke-Exercise 'compare' }
    'all' {        # todo sin pausas, para comprobar la instalación
        try {
            & "$PSScriptRoot\create_source.ps1" *> $null
            if ($LASTEXITCODE -eq 0) { Write-Host "Sistema de ventas creado." }
        } catch { Write-Host "create_source.ps1 falló: $_" }
        Invoke-Dag 'sales_star_etl' '{"seconds_per_month":0}'; Write-Host ''
        $env:NO_PAUSE = '1'
        Invoke-PredictAndReveal 'grain'; Write-Host ''
        Invoke-PredictAndReveal 'scd'; Write-Host ''
        Remove-Item Env:NO_PAUSE
        Invoke-Exercise 'business_questions'; Write-Host ''
        Invoke-Exercise 'compare'
    }
    'verify' {     # comprueba el SQL que escribió el asistente: .\run.ps1 verify assistant\mi_consulta.sql
        if (-not $Arg2) { Write-Host "Indique el archivo: .\run.ps1 verify assistant\mi_consulta.sql"; exit 1 }
        if (-not (Test-Path -LiteralPath $Arg2 -PathType Leaf)) { Write-Host "No existe ${Arg2}: guarde primero ahí el SQL que le dio el asistente (o pruebe con assistant\reference.sql)."; exit 1 }
        $file = Get-Item -LiteralPath $Arg2
        if ($file.DirectoryName -ne (Join-Path $PSScriptRoot 'assistant')) {
            Write-Host "El archivo debe estar dentro de la carpeta assistant\ (solo esa carpeta la ve el almacén). Muévalo allí y repita."; exit 1
        }
        Invoke-Psql -f /assistant/verify.sql -v "file=/assistant/$($file.Name)"
    }
    'psql'        { & docker compose exec warehouse psql -U almacen -d almacen }
    'psql-source' { & docker compose exec source_db psql -U ventas -d ventas }
    'reset' {
        Invoke-Psql -c "TRUNCATE exercises.results;"
        if ($LASTEXITCODE -eq 0) { Write-Host "Tabla de resultados vacía." }
    }
    default {
        Write-Host @'
Uso: .\run.ps1 <comando>        (en el orden de la guía)

  Preparar
    links            Enlaces de Airflow y de los dos pgweb, y el estado de los contenedores
    airflow-password Usuario y contraseña para entrar en Airflow
    dags             Lista los dos DAG de la práctica (si no salen, Airflow aún arranca)

  Mover los datos (antes: .\create_source.ps1 crea el sistema de ventas)
    etl [seg]        DAG sales_star_etl: extract (ingesta) → transform → load; el hecho se carga
                     mes a mes (pausa por mes, 2 s por defecto) para verlo crecer en pgweb

  Ejercicios de clase (necesitan la ingesta)
    grain            Ejercicio 1 · el grano (sumar una medida de otro grano)
    scd              Ejercicio 2 · SCD tipo 1 y tipo 2 sobre la región
    scd-airflow      El mismo cambio en Airflow (DAG branch_region_scd), con tipo 1 y con tipo 2
    questions        Ejercicio 3 · la estrella responde las preguntas del negocio
    red-demo         Un control de calidad en rojo: rompe el grano y repite solo la tarea load
    compare          Tabla final: qué cifra ve la gerencia con cada error

  Otros
    all              Todo sin pausas (para comprobar la instalación)
    verify <archivo> Comprueba el SQL que le dio el asistente (paso opcional)
    psql             Abre psql en el almacén · psql-source: en el sistema de ventas
    reset            Vacía la tabla de resultados
'@
    }
}
