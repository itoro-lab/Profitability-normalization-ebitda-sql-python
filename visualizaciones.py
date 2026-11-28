from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd


def preparar_carpeta_salida(carpeta: str = "outputs") -> Path:
    ruta = Path(carpeta)
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def exportar_tablas(
    df_comp: pd.DataFrame,
    df_ebitda: pd.DataFrame,
    df_sens: pd.DataFrame,
    carpeta: str = "outputs",
) -> None:
    salida = preparar_carpeta_salida(carpeta)

    df_comp.to_csv(salida / "tabla_real_vs_ppto.csv", index=False)
    df_ebitda.to_csv(salida / "tabla_ebitda_normalizado.csv", index=False)
    df_sens.to_csv(salida / "tabla_sensibilidad_precios.csv", index=False)

    resumen_txt = [
        "=== TABLA 1: REAL VS. PRESUPUESTO ===",
        df_comp.to_string(index=False),
        "\n=== TABLA 2: EBITDA REPORTADO VS. NORMALIZADO ===",
        df_ebitda.to_string(index=False),
        "\n=== TABLA 3: SENSIBILIDAD DE PRECIOS ===",
        df_sens.to_string(index=False),
    ]
    (salida / "resumen_tablas.txt").write_text("\n".join(resumen_txt), encoding="utf-8")
    print(f"Tablas guardadas en '{salida.resolve()}'.")


def graficar_margen_producto(
    df_comp: pd.DataFrame,
    producto_id: str,
    margen_objetivo_pct: float,
    carpeta: str = "outputs",
) -> None:
    salida = preparar_carpeta_salida(carpeta)
    df_prod = df_comp[df_comp["producto_id"] == producto_id].sort_values("periodo")

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(
        df_prod["periodo"],
        df_prod["mb_pct_real"],
        marker="o",
        linewidth=2.2,
        label=f"Margen Bruto Real % ({producto_id})",
    )
    ax.axhline(
        margen_objetivo_pct,
        linestyle="--",
        linewidth=1.5,
        label=f"Margen Objetivo ({margen_objetivo_pct:.1f}%)",
    )

    ax.set_title(f"Evolución Mensual de Margen Bruto % - {producto_id}")
    ax.set_xlabel("Periodo")
    ax.set_ylabel("Margen Bruto (%)")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend()

    fig.tight_layout()
    fig.savefig(salida / f"linea_margen_{producto_id.lower()}.png", dpi=150)
    plt.close(fig)


def graficar_ebitda_normalizado(
    df_ebitda: pd.DataFrame,
    sucursal: str = "Centro",
    carpeta: str = "outputs",
) -> None:
    salida = preparar_carpeta_salida(carpeta)
    df_sub = df_ebitda[df_ebitda["sucursal"] == sucursal].sort_values("periodo")

    x = range(len(df_sub))
    ancho = 0.38

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.bar(
        [i - ancho / 2 for i in x],
        df_sub["ebitda_reportado"],
        width=ancho,
        label="EBITDA Reportado",
    )
    ax.bar(
        [i + ancho / 2 for i in x],
        df_sub["ebitda_normalizado"],
        width=ancho,
        label="EBITDA Normalizado (sin one-off)",
    )

    ax.set_title(f"EBITDA Reportado vs. Normalizado - Sucursal {sucursal}")
    ax.set_xlabel("Periodo")
    ax.set_ylabel("Monto ($)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(df_sub["periodo"], rotation=45)
    ax.axhline(0, linewidth=0.9)
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax.legend()

    fig.tight_layout()
    fig.savefig(salida / f"barras_ebitda_{sucursal.lower()}.png", dpi=150)
    plt.close(fig)


def graficar_sensibilidad_precios(
    df_sens: pd.DataFrame,
    producto_id: str,
    carpeta: str = "outputs",
) -> None:
    salida = preparar_carpeta_salida(carpeta)

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.bar(
        df_sens["alza_precio"],
        df_sens["ganancia_marginal_mb"],
        width=0.5,
    )

    ax.set_title(f"Ganancia Marginal Anual en Margen Bruto por Alza de Precio ({producto_id})")
    ax.set_xlabel("Escenario de Alza de Precio")
    ax.set_ylabel("Ganancia Marginal Anual ($)")
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)

    fig.tight_layout()
    fig.savefig(salida / f"barras_sensibilidad_{producto_id.lower()}.png", dpi=150)
    plt.close(fig)