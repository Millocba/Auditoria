import pandas as pd
import re
import os

# ============================
# CONFIGURACIÓN
# ============================
DIR_INPUT = r"D:\Auditoria\proyecto_indicadores\data\input"
DIR_OUT   = r"D:\Auditoria\proyecto_indicadores\data\output"

# Tolerancias (ajustables)
TIME_TOL_MIN      = 60    # ± 60 minutos (match "estricto")
TIME_TOL_EXT_MIN  = 180   # ± 180 minutos (match "extendido" para análisis de perdidos)
ODO_TOL           = 3     # ± 3 km
LIT_TOL           = 0.5   # ± 0.5 litros

os.makedirs(DIR_OUT, exist_ok=True)


# ============================
# FUNCIONES AUXILIARES
# ============================

def detectar_archivo(path: str):
    """Detecta si un Excel es RIGCOM o YPF según sus columnas."""
    df = pd.read_excel(path)
    cols = df.columns.str.lower().tolist()

    if "odometroregistrado" in cols:
        rol = "rigcom"
    elif "litros unidades" in cols or "producto" in cols:
        rol = "ypf"
    else:
        rol = "desconocido"
    return rol, df


def extract_dni_rig(text):
    """Extrae DNI del campo 'solicitante' en RIGCOM."""
    if isinstance(text, str):
        m = re.search(r"dni[: ]+(\d+)", text, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


def normalize_dni_ypf(x):
    """Normaliza DNI en YPF (suele venir como float con .0)."""
    try:
        return str(int(float(x)))
    except Exception:
        return None


def cargar_archivos():
    """Busca en DIR_INPUT los Excel y detecta cuál es RIGCOM y cuál es YPF."""
    archivos = []
    for root, dirs, files in os.walk(DIR_INPUT):
        for f in files:
            if f.lower().endswith(".xlsx"):
                archivos.append(os.path.join(root, f))

    rig = None
    ypf = None
    RIG_PATH = None
    YPF_PATH = None

    for archivo in archivos:
        rol, df = detectar_archivo(archivo)
        print(f"Detectado: {rol.upper()} → {archivo}")

        if rol == "rigcom" and rig is None:
            rig = df.copy()
            RIG_PATH = archivo
        elif rol == "ypf" and ypf is None:
            ypf = df.copy()
            YPF_PATH = archivo

    if rig is None or ypf is None:
        raise Exception("No se pudieron detectar correctamente los archivos YPF/RIGCOM.")

    print("\n========================================")
    print("Archivo RIGCOM DETECTADO:", RIG_PATH)
    print("Archivo YPF DETECTADO:   ", YPF_PATH)
    print("========================================\n")

    rig.columns = rig.columns.str.lower()
    ypf.columns = ypf.columns.str.lower()

    print("Columnas RIGCOM:", rig.columns.tolist())
    print("Columnas YPF:   ", ypf.columns.tolist())

    return rig, ypf


def preprocess_rig(rig: pd.DataFrame) -> pd.DataFrame:
    """Preprocesa RIGCOM: ids, dni, datetime, numéricos, dominio."""
    rig = rig.reset_index(drop=True)
    rig["rig_id"] = rig.index

    # DNI
    rig["dni"] = rig["solicitante"].apply(extract_dni_rig)

    # Fecha + hora
    rig["fecha"] = rig["fecha"].astype(str)
    rig["hora"] = rig["hora"].astype(str)
    rig["dt_rig"] = pd.to_datetime(
        rig["fecha"] + " " + rig["hora"],
        errors="coerce",
        dayfirst=True
    )

    # Numéricos
    rig["odo_rig"] = pd.to_numeric(rig["odometroregistrado"], errors="coerce")
    rig["litros_rig"] = pd.to_numeric(rig["litroscargados"], errors="coerce")

    # Dominio normalizado: mayúsculas + sin espacios internos
    rig["dominio"] = (
        rig["dominio"]
        .astype(str)
        .str.upper()
        .str.replace(r"\s+", "", regex=True)  # borra todos los espacios
    )

    return rig


def preprocess_ypf(ypf: pd.DataFrame) -> pd.DataFrame:
    """Preprocesa YPF: ids, dni, datetime, numéricos, dominio."""
    ypf = ypf.reset_index(drop=True)
    ypf["ypf_id"] = ypf.index

    # DNI
    ypf["dni"] = ypf["nro identificacion conductor"].apply(normalize_dni_ypf)

    # Fecha/hora
    ypf["dt_ypf"] = pd.to_datetime(
        ypf["fecha"],
        errors="coerce",
        dayfirst=True
    )

    # Numéricos
    ypf["odo_ypf"] = pd.to_numeric(ypf["odometro"], errors="coerce")
    ypf["litros_ypf"] = pd.to_numeric(ypf["litros unidades"], errors="coerce")

    # Dominio en YPF = identificacion tarjeta, normalizado igual que en RIGCOM
    ypf["dominio"] = (
        ypf["identificacion tarjeta"]
        .astype(str)
        .str.upper()
        .str.replace(r"\s+", "", regex=True)
    )


    return ypf


def construir_matches(rig: pd.DataFrame, ypf: pd.DataFrame) -> pd.DataFrame:
    """
    Construye tabla de matches candidato RIGCOM → YPF.

    Lógica:
    - Si tarjetadni == True  → merge por DNI solamente (no se exige dominio).
    - Si tarjetadni == False → merge por DNI + dominio.
    - Se calculan diferencias de tiempo, odómetro y litros.
    - Solo se conservan candidatos dentro de la ventana de tiempo extendida
      (|dt_rig - dt_ypf| <= TIME_TOL_EXT_MIN).
    - Para cada rendición (rig_id) se elige el candidato con menor diferencia de tiempo.
    - match_completo exige:
        * tener YPF
        * match_tiempo (ventana estricta)
        * match_odo (si ambos odómetros son válidos)
        * match_litros
    """

    rig = rig.copy()
    ypf = ypf.copy()

    # Asegurar existencia de tarjetadni
    if "tarjetadni" not in rig.columns:
        rig["tarjetadni"] = False

    # --- Split según tipo de tarjeta ---
    rig_tdni_true = rig[rig["tarjetadni"] == True].copy()
    rig_tdni_false = rig[rig["tarjetadni"] != True].copy()

    # --- Casos tarjeta DNI (solo DNI) ---
    merged_true = rig_tdni_true.merge(
        ypf,
        on=["dni"],
        how="left",
        suffixes=("_rig", "_ypf"),
    )
    merged_true["match_por_dominio"] = False  # dominio NO es requisito

    # --- Casos tarjeta vehicular (DNI + dominio) ---
    merged_false = rig_tdni_false.merge(
        ypf,
        on=["dni", "dominio"],
        how="left",
        suffixes=("_rig", "_ypf"),
    )
    merged_false["match_por_dominio"] = True  # dominio SÍ es parte del criterio

    # Unificar
    merged = pd.concat([merged_true, merged_false], ignore_index=True, sort=False)

    if merged.empty:
        return merged

    # ============================
    # Cálculo de diferencias
    # ============================

    # Diferencia de tiempo en minutos
    merged["min_diff"] = (merged["dt_rig"] - merged["dt_ypf"]).abs() / pd.Timedelta(minutes=1)

    # Odómetro: ignorar cuando alguno es 0 o NaN
    merged["odo_diff"] = (merged["odo_rig"] - merged["odo_ypf"]).abs()
    cond_odo_usado = (
        merged["odo_rig"].notna()
        & merged["odo_ypf"].notna()
        & (merged["odo_rig"] != 0)
        & (merged["odo_ypf"] != 0)
    )
    merged["match_odo"] = False
    # Si no se puede usar odómetro, NO penaliza (se considera que matchea)
    merged.loc[~cond_odo_usado, "match_odo"] = True
    merged.loc[cond_odo_usado, "match_odo"] = merged.loc[cond_odo_usado, "odo_diff"] <= ODO_TOL

    # Litros
    merged["lit_diff"] = (merged["litros_rig"] - merged["litros_ypf"]).abs()
    merged["match_litros"] = merged["lit_diff"] <= LIT_TOL

    # Tiempo: estricto y extendido
    merged["match_tiempo"] = merged["min_diff"] <= TIME_TOL_MIN
    merged["match_tiempo_ext"] = merged["min_diff"] <= TIME_TOL_EXT_MIN

    # ============================
    # Filtro por ventana extendida
    # ============================

    # Solo considerar candidatos razonables en el tiempo
    merged = merged[merged["match_tiempo_ext"]].copy()

    if merged.empty:
        # No hay ningún YPF dentro de la ventana extendida para ninguna rendición
        return merged

    # ============================
    # Elegir MEJOR candidato por rig_id
    # ============================

    # Ordenamos por diferencia de tiempo (y luego por litros, por si querés un segundo criterio)
    merged = merged.sort_values(["rig_id", "min_diff", "lit_diff"])

    # Para cada rig_id nos quedamos con el índice de la fila con menor min_diff
    idx_best = merged.groupby("rig_id")["min_diff"].idxmin()
    merged = merged.loc[idx_best].copy()

    # ============================
    # Flags finales
    # ============================

    merged["tiene_ypf"] = merged["ypf_id"].notna()

    merged["match_completo"] = (
        merged["tiene_ypf"]
        & merged["match_tiempo"]   # ventana estricta
        & merged["match_odo"]
        & merged["match_litros"]
    )

    return merged.reset_index(drop=True)


def clasificar_resultados(merged: pd.DataFrame, rig: pd.DataFrame, ypf: pd.DataFrame):
    """Construye dataframes de coincidencias, diferencias y no encontrados."""
    # Coincidencias estrictas
    df_coinc = merged[merged["match_completo"]].copy()

    # Diferencias: hay YPF, pero falla algún criterio (tiempo, odo, litros)
    df_diff = merged[
        (merged["tiene_ypf"])
        & (~merged["match_completo"])
    ].copy()

    # RIGCOM sin ningún candidato YPF (ni siquiera por DNI/dom)
    rig_ids_con_ypf = set(merged.loc[merged["tiene_ypf"], "rig_id"])
    rig_ids_todos = set(rig["rig_id"])
    rig_ids_sin_ypf = rig_ids_todos - rig_ids_con_ypf

    df_rig_sin_ypf = rig[rig["rig_id"].isin(rig_ids_sin_ypf)].copy()
    df_rig_sin_ypf["origen"] = "RIGCOM_sin_YPF"

    # YPF sin ningún match de RIGCOM
    ypf_ids_con_rig = set(merged.loc[merged["tiene_ypf"], "ypf_id"].dropna())
    ypf_ids_todos = set(ypf["ypf_id"])
    ypf_ids_sin_rig = ypf_ids_todos - ypf_ids_con_rig

    df_ypf_sin_rig = ypf[ypf["ypf_id"].isin(ypf_ids_sin_rig)].copy()
    df_ypf_sin_rig["origen"] = "YPF_sin_RIGCOM"

    df_no_encontrados = pd.concat(
        [df_rig_sin_ypf, df_ypf_sin_rig],
        ignore_index=True,
        sort=False
    )

    return df_coinc, df_diff, df_no_encontrados


def construir_kpis(df_coinc, df_diff, df_rig_sin_ypf, df_ypf_sin_rig, rig, ypf):
    total_rig = len(rig)
    total_ypf = len(ypf)

    kpis = []
    kpis.append(("Total registros RIGCOM", total_rig))
    kpis.append(("Total registros YPF", total_ypf))
    kpis.append(("Coincidencias completas", len(df_coinc)))
    kpis.append(("Con diferencias", len(df_diff)))
    kpis.append(("RIGCOM sin YPF", len(df_rig_sin_ypf)))
    kpis.append(("YPF sin RIGCOM", len(df_ypf_sin_rig)))

    if total_rig > 0:
        kpis.append(("Porcentaje coincidencias sobre RIGCOM", len(df_coinc) / total_rig))
    if total_ypf > 0:
        kpis.append(("Porcentaje coincidencias sobre YPF", len(df_coinc) / total_ypf))

    kpis.append(("Tolerancia tiempo estricto (minutos)", TIME_TOL_MIN))
    kpis.append(("Tolerancia tiempo extendido (minutos)", TIME_TOL_EXT_MIN))
    kpis.append(("Tolerancia odómetro (km)", ODO_TOL))
    kpis.append(("Tolerancia litros", LIT_TOL))

    df_kpis = pd.DataFrame(kpis, columns=["KPI", "Valor"])
    return df_kpis


def resumen_por_dominio(rig: pd.DataFrame, ypf: pd.DataFrame) -> pd.DataFrame:
    """Construye resumen de litros/cargas por dominio en ambos sistemas."""
    rig_group = rig.groupby("dominio").agg(
        cargas_rig=("rig_id", "count"),
        litros_rig=("litros_rig", "sum")
    )

    ypf_group = ypf.groupby("dominio").agg(
        cargas_ypf=("ypf_id", "count"),
        litros_ypf=("litros_ypf", "sum")
    )

    resumen = rig_group.join(ypf_group, how="outer").fillna(0)

    resumen["dif_cargas"] = resumen["cargas_rig"] - resumen["cargas_ypf"]
    resumen["dif_litros"] = resumen["litros_rig"] - resumen["litros_ypf"]

    return resumen.reset_index()  # dominio vuelve a ser columna


def reordenar_columnas_auditoria(df: pd.DataFrame) -> pd.DataFrame:
    """Reordena columnas para que en la auditoría se vea primero lo importante."""
    cols_preferidas = [
        "dt_rig", "dt_ypf",
        "dominio",
        "solicitante",
        "dni",
        "litros_rig", "litros_ypf", "lit_diff",
        "odo_rig", "odo_ypf", "odo_diff",
        "min_diff",
        "match_tiempo", "match_tiempo_ext",
        "match_odo", "match_litros",
        "tarjetadni",
        "dependencia", "dependeciamovil",
        "establecimiento", "estacionservicio", "direcciongral",
    ]

    # Filtrar solo las que existan y luego agregar el resto
    cols_existentes = [c for c in cols_preferidas if c in df.columns]
    otras = [c for c in df.columns if c not in cols_existentes]
    return df[cols_existentes + otras]


# ============================
# MAIN
# ============================

if __name__ == "__main__":
    # 1) Cargar y normalizar
    rig_raw, ypf_raw = cargar_archivos()
    rig = preprocess_rig(rig_raw)
    ypf = preprocess_ypf(ypf_raw)

    # 2) Construir matches candidatos
    merged = construir_matches(rig, ypf)

    # 3) Clasificar resultados
    df_coinc, df_diff, df_no_encontrados = clasificar_resultados(merged, rig, ypf)

    # Para KPIs, necesitamos los "sin YPF" y "sin RIG" ya separados:
    df_rig_sin_ypf = df_no_encontrados[df_no_encontrados["origen"] == "RIGCOM_sin_YPF"].copy()
    df_ypf_sin_rig = df_no_encontrados[df_no_encontrados["origen"] == "YPF_sin_RIGCOM"].copy()

    # 4) KPIs
    df_kpis = construir_kpis(df_coinc, df_diff, df_rig_sin_ypf, df_ypf_sin_rig, rig, ypf)

    # 5) Resumen por dominio
    df_resumen_dom = resumen_por_dominio(rig, ypf)

    # 6) Reordenar columnas de auditoría para Coincidencias y Diferencias
    df_coinc_ord = reordenar_columnas_auditoria(df_coinc)
    df_diff_ord = reordenar_columnas_auditoria(df_diff)

    # 7) Exportar Excel final
    output_file = os.path.join(DIR_OUT, "auditoria_combustible_enero_v2.xlsx")

    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        df_coinc_ord.to_excel(writer, sheet_name="Coincidencias", index=False)
        df_diff_ord.to_excel(writer, sheet_name="Diferencias", index=False)
        df_no_encontrados.to_excel(writer, sheet_name="NoEncontrados", index=False)
        df_resumen_dom.to_excel(writer, sheet_name="ResumenPorDominio", index=False)
        df_kpis.to_excel(writer, sheet_name="KPIs", index=False)

    print(f"\nARCHIVO GENERADO: {output_file}")
