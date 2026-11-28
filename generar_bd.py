import sqlite3
import pandas as pd
import numpy as np


def construir_base(db_path: str = "finanzas_operativas.db", seed: int = 42) -> None:
    np.random.seed(seed)
    conn = sqlite3.connect(db_path)

    productos = pd.DataFrame({
        "producto_id": ["P01", "P02", "P03", "P04"],
        "nombre_producto": [
            "Insumos Industriales",
            "Mantenimiento Preventivo",
            "Equipos Especializados",
            "Repuestos Críticos",
        ],
        "categoria": ["Consumo", "Servicios", "Capex", "Consumo"],
        "margen_objetivo": [0.32, 0.45, 0.25, 0.38],
    })
    productos.to_sql("dim_productos", conn, if_exists="replace", index=False)

    meses = pd.date_range("2025-01-01", "2025-12-01", freq="MS")
    sucursales = ["Norte", "Centro", "Sur"]
    registros = []
    tx_id = 1000

    for fecha in meses:
        for suc in sucursales:
            for _, prod in productos.iterrows():
                n_tx = np.random.randint(15, 25)
                for _ in range(n_tx):
                    tx_id += 1
                    unidades = int(np.random.randint(5, 80))
                    precio_unit = float(np.random.uniform(100, 500))
                    ingreso = round(unidades * precio_unit, 2)

                    factor_costo = 1 - prod["margen_objetivo"]
                    if prod["producto_id"] == "P03" and fecha.month >= 8:
                        factor_costo += 0.11

                    costo_directo = round(
                        ingreso * factor_costo * np.random.uniform(0.95, 1.05), 2
                    )
                    fecha_str = (
                        fecha.strftime("%Y-%m-%d")
                        if tx_id % 7 != 0
                        else fecha.strftime("%d/%m/%Y")
                    )

                    registros.append({
                        "tx_id": tx_id,
                        "fecha": fecha_str,
                        "sucursal": suc if tx_id % 19 != 0 else suc.lower(),
                        "producto_id": prod["producto_id"],
                        "unidades": unidades,
                        "ingreso_neto": ingreso,
                        "costo_directo": None if tx_id % 23 == 0 else costo_directo,
                    })

    df_ventas = pd.DataFrame(registros)
    duplicados = df_ventas.sample(12, random_state=seed)
    df_ventas = pd.concat([df_ventas, duplicados], ignore_index=True)
    df_ventas.to_sql("fact_transacciones", conn, if_exists="replace", index=False)

    opex_data = []
    for fecha in meses:
        for suc in sucursales:
            gasto_base = float(np.random.uniform(18000, 24000))
            nota = "Operacion normal"
            if fecha.month == 10 and suc == "Centro":
                gasto_base += 45000.0
                nota = "Indemnizacion y reestructuracion puntual"
            opex_data.append({
                "periodo": fecha.strftime("%Y-%m"),
                "sucursal": suc,
                "gasto_opex": round(gasto_base, 2),
                "observacion": nota,
            })
    pd.DataFrame(opex_data).to_sql("fact_opex", conn, if_exists="replace", index=False)

    ppto_data = []
    for fecha in meses:
        for _, prod in productos.iterrows():
            ppto_ing = float(np.random.uniform(180000, 240000))
            ppto_mb = round(ppto_ing * prod["margen_objetivo"], 2)
            ppto_data.append({
                "periodo": fecha.strftime("%Y-%m"),
                "producto_id": prod["producto_id"],
                "ingreso_ppto": round(ppto_ing, 2),
                "margen_bruto_ppto": ppto_mb,
            })
    pd.DataFrame(ppto_data).to_sql("fact_presupuesto", conn, if_exists="replace", index=False)

    conn.close()
    print(f"Base creada correctamente en '{db_path}'.")


if __name__ == "__main__":
    construir_base()