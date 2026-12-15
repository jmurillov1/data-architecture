# Copia de las fuentes

El pipeline lee siempre estos archivos. Descargados o comparados con el origen oficial el 2026-12-14.

| Archivo | Institución | Contenido | Licencia |
|---|---|---|---|
| `sri_2025.csv.gz` | Servicio de Rentas Internas | CSV de recaudación 2025 completo, comprimido sin cambios | Creative Commons Attribution (datosabiertos.gob.ec) |
| `dpa_2022.xlsx` | INEC | Clasificador Geográfico Estadístico 2022, original | no comprobada |
| `dpa_2026.xlsx` | INEC | versión 2026 v2, solo como evidencia de que el clasificador cambia | no comprobada |
| `inec_population.csv.gz` | INEC | extracto de la hoja 3.1: cantón, edad y columna `Total` de 2010 a 2035, sin separar por sexo | CC-BY-4.0 según la ficha de la práctica C; no comprobada en el sitio del INEC |

## Origen

- SRI: `https://descargas.sri.gob.ec/download/datosAbiertos/sri_recaudacion_2025.csv`
- DPA 2022: `https://www.ecuadorencifras.gob.ec/documentos/web-inec/Cartografia/Clasificador_Geografico/CLASIFICADOR%20GEOGRAFICO_2022.zip`
- DPA 2026: `https://www.ecuadorencifras.gob.ec/documentos/web-inec/Cartografia/Clasificador_Geografico/CLASIFICADOR_GEOGRAFICO_2026.zip`
- Población: `https://www.ecuadorencifras.gob.ec/documentos/web-inec/Poblacion_y_Demografia/Proyecciones_Poblacionales/censo_2022/revision_2024_areas/Tabulados_Estimacion_Proyeccion_v2.xlsx`

## SHA-256

| Archivo | Del archivo guardado | Del original del que sale |
|---|---|---|
| `sri_2025.csv.gz` | `4852dc669f00a430c57be0e65a7899238d42df2ac5ce081d035747a429b502f7` | CSV: `d6ec28197b6b85f2ce05cf12c076d34556e7c99cff49e4ad6d0995639fed1c4d` |
| `dpa_2022.xlsx` | `92431571155959628fe8f713011b2527d4b45eefa0a077e77878e587be2e99ac` | el mismo, dentro del ZIP |
| `dpa_2026.xlsx` | `4130f4dafcca27bf4bbe469fde65f629c3f232c041bff2bd44462db2ce6d998e` | el mismo, dentro del ZIP |
| `inec_population.csv.gz` | `94b2a555c3f111464db1bcc54c5f2148fa8eae65b9174dcc6f0164ea2e10ea67` | XLSX: `35dba440e116cad9e606d58960c1c27affc690392f6a29eacf651309bc5e01cd` |
