import re
import pandas as pd
import geopandas as gpd
import unidecode
from fuzzywuzzy import fuzz, process
# --- Diccionario completo de cabeceras (TU DICCIONARIO COMPLETO) ---
from .cabeceras_diccionario_completo import cabeceras  

# ----------------------------------------------
# 🔧 Normalizadores
# ----------------------------------------------
def norm_base(x: str) -> str:
    return unidecode.unidecode(str(x).upper().strip())


STOPWORDS_DEP = {
    "COMISARIA","COMISARIA DTTO","DTTO","SUBCOMISARIA","SUBCRIA","CRIA",
    "DESTACAMENTO","DEST","DIVISION","DIV","SECCION","SEC",
    "ZONA","INSPECCION","AREA","DPTO","D.P","D.","P.",
    "DEPARTAMENTO","DEPARTAMENTAL","DEPARTAMENTALES",
    "U.R.D","URD","DIR","DIRECCION","GRAL","GENERAL",
    "JEFATURA","SUBJEFATURA",
    "POLICIAL","POLICIA","RURAL","PATRULLA","CONJUNTAS","INTERIOR",
    "SEOM","S.E.O.M.","INFANTERIA","GUARDIA","INVESTIGACIONES","CRIMINALES",
    "VIGILANCIA","ESPECIAL","ESPECIALES","CENTRO","REGIONAL",
    "FORMACION","CAPACITACION","CINTURON","VERDE","NORTE","SUR",
}


def limpiar_dependencia(dep: str) -> str:
    t = norm_base(dep)
    t = re.sub(r"[.,;/\-]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()

    tokens = []
    for tk in t.split():
        if tk in STOPWORDS_DEP:
            continue
        if len(tk) <= 2:
            continue
        tokens.append(tk)

    return " ".join(tokens)


# ----------------------------------------------
# 📌 FUNCIÓN PRINCIPAL y helpers refactorizados
# ----------------------------------------------
MATCH_THRESHOLD = 88

def _is_capital(ambito_norm: str) -> bool:
    return ambito_norm == "CAPITAL"

def _match_cabecera(t_dep_raw: str, t_dep_clean: str, cabeceras_dict):
    for clave, valor in cabeceras_dict.items():
        c_norm = norm_base(clave)
        if c_norm in t_dep_raw or c_norm in t_dep_clean:
            return valor
    return None

def _direct_localidad_match(t_dep_clean: str, localidades_norm: dict):
    for loc_orig, loc_norm in localidades_norm.items():
        if loc_norm in t_dep_clean:
            return loc_orig
    return None

def _fuzzy_localidad_match(t_dep_clean: str, localidades_norm: dict, localidades_norm_vals: list):
    if not t_dep_clean:
        return None
    match = process.extractOne(t_dep_clean, localidades_norm_vals, scorer=fuzz.partial_ratio)
    if not match:
        return None
    loc_match_norm, score = match
    if score and score >= MATCH_THRESHOLD:
        for loc_orig, loc_norm in localidades_norm.items():
            if loc_norm == loc_match_norm:
                return loc_orig
    return None

def _direct_departamento_match(t_dep_clean: str, departamentos_norm: dict, cabeceras_dict):
    for dept_orig, dept_norm in departamentos_norm.items():
        if dept_norm in t_dep_clean:
            return cabeceras_dict.get(dept_orig, "Córdoba")
    return None

def _fuzzy_departamento_match(t_dep_clean: str, departamentos_norm: dict, departamentos_norm_vals: list, cabeceras_dict):
    if not t_dep_clean:
        return None
    match = process.extractOne(t_dep_clean, departamentos_norm_vals, scorer=fuzz.partial_ratio)
    if not match:
        return None
    dept_match_norm, score = match
    if score and score >= MATCH_THRESHOLD:
        for dept_orig, dept_norm in departamentos_norm.items():
            if dept_norm == dept_match_norm:
                return cabeceras_dict.get(dept_orig, "Córdoba")
    return None

def detectar_localidad(ambito, dependencia,
                       localidades_norm, localidades_norm_vals,
                       departamentos_norm, departamentos_norm_vals,
                       cabeceras_dict):
    t_amb = norm_base(ambito)
    t_dep_raw = norm_base(dependencia)
    t_dep_clean = limpiar_dependencia(dependencia)

    # 0) ÁMBITO CAPITAL → Córdoba
    if _is_capital(t_amb):
        return "Córdoba"

    # 1) Coincidencia exacta con diccionario
    res = _match_cabecera(t_dep_raw, t_dep_clean, cabeceras_dict)
    if res:
        return res

    # 2) Coincidencia directa con localidades oficiales
    res = _direct_localidad_match(t_dep_clean, localidades_norm)
    if res:
        return res

    # 3) Fuzzy match con localidades
    res = _fuzzy_localidad_match(t_dep_clean, localidades_norm, localidades_norm_vals)
    if res:
        return res

    # 4) Departamentos directos
    res = _direct_departamento_match(t_dep_clean, departamentos_norm, cabeceras_dict)
    if res:
        return res

    # 5) Fuzzy match con departamentos
    res = _fuzzy_departamento_match(t_dep_clean, departamentos_norm, departamentos_norm_vals, cabeceras_dict)
    if res:
        return res

    # 6) Último recurso
    return "Córdoba"

def procesar_localidades(df_flota: pd.DataFrame, geojson_path: str,
                         debug: bool = False):
    """
    Devuelve df_flota con columna localidad_asignada + sospechosos
    """

    # --- Cargar geojson ---
    geo = gpd.read_file(geojson_path)

    # --- Localidades oficiales ---
    localidades_norm = {loc: norm_base(loc) for loc in geo["NAM"].dropna().unique()}
    localidades_norm_vals = list(localidades_norm.values())

    # --- Departamentos ---
    departamentos_norm = {d: norm_base(d) for d in geo["NAM_DE"].dropna().unique()}
    departamentos_norm_vals = list(departamentos_norm.values())

    # ============================================================
    # 🔥 Aplicar matching (delegado a helpers)
    # ============================================================
    df_flota = df_flota.copy()
    df_flota["localidad_asignada"] = df_flota.apply(
        lambda r: detectar_localidad(
            r.get("Ámbito", ""), r["Dependencia"],
            localidades_norm, localidades_norm_vals,
            departamentos_norm, departamentos_norm_vals,
            cabeceras
        ),
        axis=1
    )

    # ============================================================
    # 🔍 Detectar casos sospechosos
    # ============================================================
    sospechosos = df_flota[
        (df_flota["localidad_asignada"] == "Córdoba")
        & (df_flota["Ámbito"].str.upper() != "CAPITAL")
    ]

    if debug:
        print("---- DEPENDENCIAS SIN MATCH ----")
        print(sospechosos["Dependencia"].value_counts().head(50))

    return df_flota, sospechosos
