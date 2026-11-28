# Análisis de Rentabilidad, Desvíos y Normalización de EBITDA

Flujo reproducible de análisis financiero orientado a evaluar calidad de datos, desvíos frente a presupuesto, normalización de resultados y sensibilidad de precios sobre información operativa y contable.

## Problema de negocio y hallazgos clave
- **Calidad y trazabilidad de datos:** Detección y depuración de registros duplicados de carga ERP, estandarización de fechas/sucursales e imputación de costos directos faltantes con respaldo en márgenes objetivo.
- **Compresión de márgenes (`P03`):** Identificación de deterioro en la línea *Equipos Especializados* a partir de agosto frente al presupuesto y al margen objetivo.
- **Normalización de EBITDA:** Aislamiento de un gasto operativo no recurrente (*one-off*) en octubre en sucursal *Centro* para distinguir el desempeño operativo recurrente del efecto puntual.
- **Sensibilidad de precios:** Simulación del impacto anual en margen bruto ante distintos escenarios de ajuste de precio en el producto foco.

## Salidas visuales y análisis
### 1. Evolución de margen bruto mensual (`P03`)
![Evolución de Margen Bruto P03](outputs/linea_margen_p03.png)

### 2. EBITDA reportado vs. normalizado (Sucursal Centro)
![EBITDA Reportado vs Normalizado Centro](outputs/barras_ebitda_centro.png)

### 3. Sensibilidad anual de margen bruto por alza de precio (`P03`)
![Sensibilidad de Precios P03](outputs/barras_sensibilidad_p03.png)

## Estructura del proyecto
- `config.json`: Parámetros y supuestos financieros configurables.
- `generar_bd.py`: Generación reproducible de la base SQLite (`finanzas_operativas.db`) con inconsistencias típicas.
- `tests_financieros.py`: Validaciones de integridad y razonabilidad financiera.
- `pipeline.py`: Consultas SQL (`JOIN`, `CASE WHEN`, `LAG` para variación MoM), limpieza en `pandas`, normalización de EBITDA y sensibilidad.
- `visualizaciones.py`: Exportación de tablas resumen (`.csv` y `.txt`) y generación de gráficos (`.png`) en `outputs/`.
- `outputs/`: Tablas y gráficos generados automáticamente al ejecutar el pipeline.

