import json
import sqlite3
import numpy as np
import pandas as pd

from generar_bd import construir_base
from tests_financieros import validar_transacciones_limpias
from visualizaciones import (
    exportar_tablas,
    graficar_ebitda_normalizado,
    graficar_margen_producto,
    graficar_sensibilidad_precios,
)




def cargar_config(ruta: str = "config.json") -> dict:
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def consultar_sql_variacion_mom(db_path: str, producto_id: str) -> pd.DataFrame:
    query = """
    WITH base_estandarizada AS (
        SELECT DISTINCT
            tx_id,
            CASE
                WHEN INSTR(fecha, '/') > 0
                THEN SUBSTR(fecha, 7, 4) || '-' || SUBSTR(fecha, 4, 2)
                ELSE SUBSTR(fecha, 1, 7)
            END AS periodo,
            producto_id,
            ingreso_neto
        FROM fact_transacciones
    ),
    resumen_mensual AS (
        SELECT
            b.periodo,
            b.producto_id,
            p.nombre_producto,
            SUM(b.ingreso_neto) AS ingreso_neto
        FROM base_estandarizada b
        LEFT JOIN dim_productos p ON b.producto_id = p.producto_id
        GROUP BY 1, 2, 3
    )
    SELECT
        periodo,
        producto_id,
        nombre_producto,
        ROUND(ingreso_neto, 2) AS ingreso_neto,
        ROUND(
            LAG(ingreso_neto) OVER (PARTITION BY producto_id ORDER BY periodo),
            2
        ) AS ingreso_mes_previo,
        ROUND(
            (ingreso_neto - LAG(ingreso_neto) OVER (PARTITION BY producto_id ORDER BY periodo))
            / NULLIF(LAG(ingreso_neto) OVER (PARTITION BY producto_id ORDER BY periodo), 0) * 100,
            2
        ) AS var_mom_pct
    FROM resumen_mensual
    WHERE producto_id = ?
    ORDER BY periodo;
    """
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(query, conn, params=(producto_id,))
    conn.close()
    return df


def ejecutar_pipeline(config: dict) -> None:
    db_path = config["db_path"]
    construir_base(db_path=db_path)

    print("\n--- 1. Consulta SQL (JOIN + LAG MoM) ---")
    df_sql_mom = consultar_sql_variacion_mom(db_path, config["producto_foco"])
    print(df_sql_mom.to_string(index=False))

    conn = sqlite3.connect(db_path)
    df_tx = pd.read_sql_query("SELECT * FROM fact_transacciones", conn)
    df_prod = pd.read_sql_query("SELECT * FROM dim_productos", conn)
    df_opex = pd.read_sql_query("SELECT * FROM fact_opex", conn)
    df_ppto = pd.read_sql_query("SELECT * FROM fact_presupuesto", conn)
    conn.close()

    # Limpieza en pandas
    df_tx = df_tx.drop_duplicates(subset=["tx_id"], keep="first").copy()
    df_tx["fecha_dt"] = pd.to_datetime(df_tx["fecha"], format="mixed", dayfirst=True)
    df_tx["periodo"] = df_tx["fecha_dt"].dt.to_period("M").astype(str)
    df_tx["sucursal"] = df_tx["sucursal"].astype(str).str.strip().str.capitalize()
    df_opex["sucursal"] = df_opex["sucursal"].astype(str).str.strip().str.capitalize()

    df_tx = df_tx.merge(df_prod, on="producto_id", how="left")
    df_tx["costo_imputado"] = df_tx["costo_directo"].isna()
    costo_estimado = df_tx["ingreso_neto"] * (1 - df_tx["margen_objetivo"])
    df_tx["costo_directo_limpio"] = np.where(
        df_tx["costo_directo"].isna(),
        costo_estimado,
        df_tx["costo_directo"],
    ).round(2)
    df_tx["margen_bruto"] = (df_tx["ingreso_neto"] - df_tx["costo_directo_limpio"]).round(2)

    validar_transacciones_limpias(df_tx, margen_min_pct=config["margen_bruto_min_alerta_pct"])

    # Real vs. Presupuesto en producto foco
    real_prod = (
        df_tx.groupby(["periodo", "producto_id", "nombre_producto"], as_index=False)
        .agg(ingreso_real=("ingreso_neto", "sum"), mb_real=("margen_bruto", "sum"))
    )
    comp = real_prod.merge(df_ppto, on=["periodo", "producto_id"], how="left")
    comp["desvio_mb"] = (comp["mb_real"] - comp["margen_bruto_ppto"]).round(2)
    comp["mb_pct_real"] = (comp["mb_real"] / comp["ingreso_real"] * 100).round(2)

    print(f"\n--- 2. Real vs. Presupuesto ({config['producto_foco']} desde {config['periodo_inicio_analisis']}) ---")
    sub_comp = comp[
        (comp["producto_id"] == config["producto_foco"])
        & (comp["periodo"] >= config["periodo_inicio_analisis"])
    ]
    print(
        sub_comp[["periodo", "ingreso_real", "mb_real", "margen_bruto_ppto", "desvio_mb", "mb_pct_real"]].to_string(
            index=False
        )
    )

    # Normalización de EBITDA por gasto no recurrente (one-off)
    mb_suc = df_tx.groupby(["periodo", "sucursal"], as_index=False)["margen_bruto"].sum()
    df_opex["es_one_off"] = df_opex["observacion"].str.contains(
        "Indemnizacion|reestructuracion", case=False, na=False
    )
    df_opex["opex_normalizado"] = np.where(
        df_opex["es_one_off"],
        df_opex["gasto_opex"] - config["monto_one_off_centro_oct"],
        df_opex["gasto_opex"],
    )
    ebitda = mb_suc.merge(df_opex, on=["periodo", "sucursal"], how="left")
    ebitda["ebitda_reportado"] = (ebitda["margen_bruto"] - ebitda["gasto_opex"]).round(2)
    ebitda["ebitda_normalizado"] = (ebitda["margen_bruto"] - ebitda["opex_normalizado"]).round(2)

    print("\n--- 3. Normalización de EBITDA Sucursal Centro (2025-09 a 2025-11) ---")
    sub_ebitda = ebitda[
        (ebitda["sucursal"] == "Centro") & (ebitda["periodo"].isin(["2025-09", "2025-10", "2025-11"]))
    ]
    print(
        sub_ebitda[["periodo", "margen_bruto", "gasto_opex", "ebitda_reportado", "ebitda_normalizado"]].to_string(
            index=False
        )
    )

    # Sensibilidad de precio anual en producto foco
    p_foco = df_tx[df_tx["producto_id"] == config["producto_foco"]]
    ing_base = p_foco["ingreso_neto"].sum()
    costo_base = p_foco["costo_directo_limpio"].sum()
    mb_base = ing_base - costo_base

    sens = []
    for alza in config["umbrales_sensibilidad_precio"]:
        nuevo_ing = ing_base * (1 + alza)
        nuevo_mb = nuevo_ing - costo_base
        sens.append({
            "alza_precio": f"{int(alza * 100)}%",
            "ingreso_anual": round(nuevo_ing, 2),
            "margen_bruto_anual": round(nuevo_mb, 2),
            "ganancia_marginal_mb": round(nuevo_mb - mb_base, 2),
        })

    print(f"\n--- 4. Sensibilidad Anual de Margen Bruto ({config['producto_foco']}) ---")
    print(pd.DataFrame(sens).to_string(index=False))

    df_sens = pd.DataFrame(sens)
    print(f"\n--- 4. Sensibilidad Anual de Margen Bruto ({config['producto_foco']}) ---")
    print(df_sens.to_string(index=False))

    # Exportar tablas y generar gráficos en outputs/
    df_prod_meta = df_prod[df_prod["producto_id"] == config["producto_foco"]]
    margen_obj_pct = float(df_prod_meta["margen_objetivo"].iloc[0]) * 100

    exportar_tablas(comp, ebitda, df_sens)
    graficar_margen_producto(comp, config["producto_foco"], margen_obj_pct)
    graficar_ebitda_normalizado(ebitda, sucursal="Centro")
    graficar_sensibilidad_precios(df_sens, config["producto_foco"])



if __name__ == "__main__":
    cfg = cargar_config()
    ejecutar_pipeline(cfg)