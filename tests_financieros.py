import pandas as pd


def validar_transacciones_limpias(df: pd.DataFrame, margen_min_pct: float = 5.0) -> None:
    if df.empty:
        raise ValueError("El dataframe de transacciones limpias está vacío.")

    if df["tx_id"].duplicated().any():
        raise ValueError("Aún existen tx_id duplicados tras la limpieza.")

    if (df["ingreso_neto"] <= 0).any():
        raise ValueError("Se detectaron ingresos netos menores o iguales a cero.")

    if df["costo_directo_limpio"].isna().any():
        raise ValueError("Quedan valores nulos en costo_directo_limpio.")

    margen_pct = (df["margen_bruto"] / df["ingreso_neto"]) * 100
    if (margen_pct < margen_min_pct).any():
        min_obs = round(margen_pct.min(), 2)
        print(f"Alerta de control: margen unitario mínimo observado de {min_obs}% (umbral: {margen_min_pct}%).")