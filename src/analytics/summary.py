import pandas as pd

def generar_resumen_flotas(df: pd.DataFrame) -> dict:
    """
    Genera el resumen de la flota activa, excluyendo vehículos con estado 'TRÁMITE EN BAJA'.

    Retorna un diccionario con todos los indicadores.
    """

    # ---------------------------
    # 1. Filtrar vehículos válidos
    # ---------------------------
    df = df.copy()
    df = df[~df["Estado"].str.upper().str.contains("BAJA")]  # excluye TRÁMITE EN BAJA

    # ---------------------------
    # 2. Totales generales
    # ---------------------------
    total_um = len(df)

    en_servicio = len(df[df["Estado"].str.upper() == "EN SERVICIO"])
    fuera_servicio = len(df[df["Estado"].str.upper() != "EN SERVICIO"])

    porc_servicio = round((en_servicio / total_um) * 100, 1) if total_um > 0 else 0
    porc_fuera = round((fuera_servicio / total_um) * 100, 1) if total_um > 0 else 0

    # ---------------------------
    # 3. Tipos de vehículos
    # ---------------------------
    tipos = (
        df["TipoVehiculo"]
        .str.upper()
        .value_counts()
        .rename("UM")
        .to_dict()
    )

    # ---------------------------
    # 4. Identificables
    # ---------------------------
    identificables = len(df[df["Identificable"].str.upper() == "SI"])
    no_identificables = len(df[df["Identificable"].str.upper() == "NO"])

    # ---------------------------
    # 5. Por ámbito (Capital / Interior)
    # ---------------------------
    capital = len(df[df["Ámbito"] == "CAPITAL"])
    interior = len(df[df["Ámbito"] == "INTERIOR"])

    # ---------------------------
    # 6. Construir el resumen
    # ---------------------------
    resumen = {
        "total_um": total_um,
        "en_servicio": en_servicio,
        "fuera_servicio": fuera_servicio,
        "porc_en_servicio": porc_servicio,
        "porc_fuera_servicio": porc_fuera,

        "tipos": tipos,

        "identificables_si": identificables,
        "identificables_no": no_identificables,

        "capital": capital,
        "interior": interior,
    }

    return resumen

def resumen_por_direccion_general(df):
    """
    Genera un resumen por cada Dirección General,
    reutilizando la función resumen_flota()
    """

    direcciones = df["DireccionGral"].dropna().unique()

    resultados = {}

    for dg in direcciones:
        df_dg = df[df["DireccionGral"] == dg]
        resultados[dg] = generar_resumen_flotas(df_dg)

    return resultados

