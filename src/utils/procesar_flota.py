import re
from fuzzywuzzy import fuzz, process
import pandas as pd
import geopandas as gpd
import unidecode


print("📥 Cargando archivos...")

df_flota = pd.read_excel("./data/output/flota_limpia.xlsx")
geo_localidades = gpd.read_file("./data/input/capa_localidadescensales_2022.geojson")

print("Archivos cargados correctamente.\n")


# =======================
# 1. NORMALIZADORES
# =======================

def norm_base(x: str) -> str:
    """Mayúsculas, sin acentos, sin espacios extremos."""
    return unidecode.unidecode(str(x).upper().strip())


# Palabras "ruido" que queremos ignorar en la dependencia
STOPWORDS_DEP = {
    "COMISARIA", "COMISARIA DTTO", "DTTO", "SUBCOMISARIA", "SUBCRIA", "CRIA",
    "DESTACAMENTO", "DEST", "DIVISION", "DIV", "SECCION", "SEC",
    "ZONA", "INSPECCION", "AREA",
    "DPTO", "D.P", "D.", "P.", "DEPARTAMENTO", "DEPARTAMENTAL", "DEPARTAMENTALES",
    "U.R.D", "URD",
    "DIR", "DIRECCION", "GRAL", "GENERAL",
    "JEFAURA", "JEFATURA", "SUBJEFATURA",
    "POLICIAL", "POLICIA",
    "RURAL", "PATRULLA", "CONJUNTAS", "INTERIOR",
    "S.E.O.M.", "SEOM", "INFANTERIA", "GUARDIA",
    "INVESTIGACIONES", "INVESTIGACION", "CRIMINALES",
    "VIGILANCIA", "ESPECIAL", "ESPECIALES",
    "CENTRO", "REGIONAL", "FORMACION", "CAPACITACION",
    "CINTURON", "VERDE", "NORTE", "SUR",
    "SUBCRIA.",
}


def limpiar_dependencia_para_match(dep: str) -> str:
    """
    Limpia la dependencia para mejorar el matching:
    - Quita puntos, comas, guiones
    - Saca 'stopwords' (COMISARIA, DIV., URD, etc.)
    - Deja solo las palabras 'clave': PUNILLA, RIO, CRUZ, ROCA, etc.
    """
    t = norm_base(dep)
    # reemplazar .,;- por espacios
    t = re.sub(r"[.,;/\-]+", " ", t)
    # colapsar espacios
    t = re.sub(r"\s+", " ", t).strip()

    tokens = []
    for tok in t.split():
        if tok in STOPWORDS_DEP:
            continue
        if len(tok) <= 2:  # ignorar cosas tipo "DE", "LA", "EL"
            continue
        tokens.append(tok)

    return " ".join(tokens)


# =======================
# 2. LISTAS NORMALIZADAS
# =======================

# Localidades
localidades_norm = {
    loc: norm_base(loc)
    for loc in geo_localidades["NAM"].dropna().unique()
}
localidades_norm_values = list(localidades_norm.values())

# Departamentos
departamentos_norm = {
    dept: norm_base(dept)
    for dept in geo_localidades["NAM_DE"].dropna().unique()
}
departamentos_norm_values = list(departamentos_norm.values())


# =======================
# 5. CABECERAS
# =======================

cabeceras = {
    # ========================
    # Cabeceras Oficiales
    # ========================
    "CALAMUCHITA": "Santa Rosa de Calamuchita",
    "CAPITAL": "Córdoba",
    "COLON": "Jesús María",
    "CRUZ DEL EJE": "Cruz del Eje",
    "GENERAL ROCA": "Villa Huidobro",
    "GENERAL SAN MARTIN": "Villa María",
    "ISCHILIN": "Deán Funes",
    "JUAREZ CELMAN": "La Carlota",
    "MARCOS JUAREZ": "Marcos Juárez",
    "MINAS": "San Carlos Minas",
    "POCHO": "Salsacate",
    "PRESIDENTE ROQUE SAENZ PENA": "Laboulaye",
    "PTE. ROQUE SAENZ PEÑA": "Laboulaye",
    "RIO CUARTO": "Río Cuarto",
    "RIO PRIMERO": "Villa Santa Rosa",
    "RIO SEGUNDO": "Río Segundo",
    "SAN ALBERTO": "Villa Cura Brochero",
    "SAN JAVIER": "Villa Dolores",
    "SAN JUSTO": "San Francisco",
    "SANTA MARIA": "Alta Gracia",
    "SOBREMONT": "Villa de María",
    "TERCERO ARRIBA": "Oliva",
    "TOTORAL": "Villa del Totoral",
    "TULUMBA": "San José de la Dormida",
    "UNION": "Bell Ville",

    # ========================
    # Ansenuza
    # ========================
    "ANSENUZA": "Miramar de Ansenuza",
    "U.R.D. ANSENUZA": "Miramar de Ansenuza",
    "COMISARIA MIRAMAR - ANSENUZA": "Miramar de Ansenuza",

    # ========================
    # Río Segundo
    # ========================
    "RIO II": "Río Segundo",
    "DIVISION INVESTIGACIONES - RIO II": "Río Segundo",

    # ========================
    # Río Cuarto
    # ========================
    "RIO IV": "Río Cuarto",
    "RIO 4": "Río Cuarto",
    "ZONA DE INSPECCION Nº 1 - RIO IV": "Río Cuarto",
    "ZONA DE INSPECCION Nº 1 - RIO 4": "Río Cuarto",
    "ZONA DE INSPECCION Nº 2 - RIO IV": "Río Cuarto",
    "DIVISION INVESTIGACIONES - RIO IV": "Río Cuarto",
    "DIV. PATRULLA RURAL - RIO IV": "Río Cuarto",
    "GRUPO ESPECIAL DE PREVENCION- RIO IV": "Río Cuarto",
    "COMISARIA DTTO. SEGUNDA- RIO IV": "Río Cuarto",
    "SUBCRIA. ABILENE - RIO IV": "Río Cuarto",
    "DESTACAMENTO RODEO VIEJO- RIO IV": "Río Cuarto",
    "CENTRO REG. FORMACION Y CAPACITAC - U.R.D. RIO IV": "Río Cuarto",

    # ========================
    # Río Seco
    # ========================
    "RIO SECO": "Villa de María",
    "U.R.D. RIO SECO": "Villa de María",
    "SECC. BRIGADA DE INVESTIGACIONES - RIO SECO": "Villa de María",
    "DIV. PATRULLA RURAL - RIO SECO": "Villa de María",

    # ========================
    # General Roca
    # ========================
    "GRAL ROCA": "General Roca",
    "GRAL.ROCA": "General Roca",
    "SUBCRIA. VILLA. VALERIA - GRAL.ROCA": "Villa Valeria",
    "DIV. PATRULLA RURAL - GRAL.ROCA": "General Roca",

    # ========================
    # Roque Sáenz Peña
    # ========================
    "U.R.D. PTE. ROQUE SAENZ PEÑA": "Laboulaye",
    "DIV. PATRULLA RURAL - ROQUE SAENZ PEÑA": "Laboulaye",
    "SECCION CANES - PTE. ROQUE SAENZ PEÑA": "Laboulaye",

    # ========================
    # Santa María
    # ========================
    "STA MARIA": "Mallín",
    "DESTACAMENTO LOS AROMOS- STA MARIA": "Villa Los Aromos",
    "DESTACAMENTO LA BOLSA- STA MARIA": "Villa La Bolsa",
    "ZONA DE INSPECCION Nº 2 DESPEÑADERO- STA MARIA": "Despeñaderos",

    # ========================
    # Marcos Juárez
    # ========================
    "U.R.D MARCO JUAREZ": "Marcos Juárez",
    "CUERPO DE VIGILANCIA ESPECIAL - U.R.D MARCO JUAREZ": "Marcos Juárez",

    # ============================
    # PUNILLA
    # ============================
    "PUNILLA": "Villa Carlos Paz",
    "U.R.D. PUNILLA": "Villa Carlos Paz",
    "U.R.D. PUNILLA NORTE": "Villa Carlos Paz",
    "DIV. ESCUADRON MOTORIZADO ENDURO - PUNILLA": "Villa Carlos Paz",
    "DIV. INFANTERIA PUNILLA - DPTO.GDIA.INF.INT.NORTE": "Villa Carlos Paz",
    "DIVISION ALCAIDIA CARLOS PAZ - U.R.D. PUNILLA": "Villa Carlos Paz",
    "DIV. PATRULLA RURAL - PUNILLA": "Villa Carlos Paz",
    "SUBCOMISARIA ICHO CRUZ - PUNILLA": "Villa Río Icho Cruz",
    "DESTACAMENTO PARQUE SIQUIMAN - PUNILLA": "Villa Parque Síquiman",
    "DESTACAMENTO SANTA CRUZ DEL LAGO - PUNILLA": "Villa Santa Cruz del Lago",
    "DIV ACCIONES CONTRA LA VIOLENCIA DE GENERO-PUNILLA": "Villa Carlos Paz",
    "DIV POLICIA BARRIAL PUNILLA - URD PUNILLA": "Villa Carlos Paz",
    "DPTO. INVESTIGACIONES CRIMINALES - U.R.D. PUNILLA": "Villa Carlos Paz",
    "DIV. S.E.O.M. PUNILLA - S.E.O.M.": "Villa Carlos Paz",
    "DIV.GUARDIA DE INFANTERIA-PUNILLA NORTE": "Villa Carlos Paz",

    # ============================
    # SIERRAS CHICAS → DEPTO. COLÓN
    # ============================
    "SIERRAS CHICAS": "Río Ceballos",
    "DIV. ADMINISTRACION Y LOGISTICA - SIERRAS CHICAS": "Río Ceballos",
    "DIV. INVESTIGACIONES - SIERRAS CHICAS": "Río Ceballos",

    # ============================
    # PATRULLA RURAL (genérico o central)
    # ============================
    "DIV. PATRULLA AMBIENTAL - D. P. RURAL CENTRO": "Córdoba",
    "DIRECCION GRAL. DE PATRULLA RURAL": "Córdoba",
    "SUBDIRECCION GRAL. DEPARTAMENTALES SUR": "Córdoba",
    "DPTO. PATRULLA RURAL CINTURON VERDE NORTE": "Córdoba",
    "DPTO. PATRULLA RURAL CINTURON VERDE SUR": "Córdoba",
    "DIV. INVESTIGACIONES NORTE - D.G.P.R.": "Córdoba",
    "DIV. INVESTIGACIONES SUR - D.P. RURAL SUR": "Córdoba",
    "DESTACAMENTO PAMPA DE OLAEN - D. P. RURAL NORTE": "Córdoba",

    # ============================
    # ESTRUCTURA CENTRAL → CÓRDOBA
    # ============================
    "DPTO. GUARDIA DE INFANTERIA INTERIOR SUR": "Córdoba",
    "SUBJEFATURA INTERIOR": "Córdoba",
    "DIR. ESPECIALES CONJUNTAS INTERIOR SUR - D.G.D.SUR": "Córdoba",
    "DPTO S.E.O.M. INTERIOR SUR - DIR. ESP. CONJ. INT.": "Córdoba",
    "DIR. ESPECIALES CONJUNTAS INTERIOR NORTE - DGDN": "Córdoba",
    "DPTO S.E.O.M. INTERIOR NORTE -DIR. ESP. CONJ. INT.": "Córdoba",

}

cabeceras.update({

    # --- Detectados en log como NO asignados ---

    # Roque Sáenz Peña
    "LA CESIRA": "La Cesira",
    "SUBCRIA LA CESIRA": "La Cesira",
    "SUBCRIA. LA CESIRA": "La Cesira",

    # Juárez Celman
    "GENERAL CABRERA": "General Cabrera",

    # Santa María
    "POTRERO DE GARAY": "Potrero de Garay",

    # Tercero Arriba
    "GENERAL DEHEZA": "General Deheza",

    # Casos rurales no oficiales pero conocidos:
    "PAMPA DE OLAEN": "Characato",            # NO está en geojson
    "POZO DE LA PAMPA": "Salsacate",          # NO está en geojson

})

# =======================
# 3. FUNCIÓN DE MATCHING
# =======================

def detectar_localidad(ambito: str, dependencia: str) -> str:
    t_amb = norm_base(ambito)
    t_dep_raw = norm_base(dependencia)
    t_dep_clean = limpiar_dependencia_para_match(dependencia)

    # --------------------------------------------
    # 0) ÁMBITO CAPITAL → Córdoba directo
    # --------------------------------------------
    if t_amb == "CAPITAL":
        return "Córdoba"

    # --------------------------------------------
    # 1) Coincidencia exacta de claves del diccionario en el texto
    #    (tanto crudo como limpio)
    # --------------------------------------------
    for clave, valor in cabeceras.items():
        c_norm = norm_base(clave)
        if c_norm in t_dep_raw or c_norm in t_dep_clean:
            return valor

    # --------------------------------------------
    # 2) Localidades oficiales contenidas en el texto limpio
    # --------------------------------------------
    for loc_orig, loc_norm in localidades_norm.items():
        if loc_norm in t_dep_clean:
            return loc_orig  # respeta escritura original del geojson

    # --------------------------------------------
    # 3) Fuzzy matching con localidades (texto limpio)
    # --------------------------------------------
    if t_dep_clean:
        loc_match_norm, score = process.extractOne(
            t_dep_clean,
            localidades_norm_values,
            scorer=fuzz.partial_ratio
        )
        if score >= 88:  # umbral ajustable
            # buscar el nombre original a partir del valor normalizado
            for loc_orig, loc_norm in localidades_norm.items():
                if loc_norm == loc_match_norm:
                    return loc_orig

    # --------------------------------------------
    # 4) Departamentos: exacto dentro del texto limpio
    # --------------------------------------------
    for dept_orig, dept_norm in departamentos_norm.items():
        if dept_norm in t_dep_clean:
            return cabeceras.get(dept_orig, "Córdoba")

    # --------------------------------------------
    # 5) Departamentos: fuzzy matching
    # --------------------------------------------
    if t_dep_clean:
        dept_match_norm, score = process.extractOne(
            t_dep_clean,
            departamentos_norm_values,
            scorer=fuzz.partial_ratio
        )
        if score >= 88:
            for dept_orig, dept_norm in departamentos_norm.items():
                if dept_norm == dept_match_norm:
                    return cabeceras.get(dept_orig, "Córdoba")

    # --------------------------------------------
    # 6) Último recurso → Córdoba (estructura central / sin info)
    # --------------------------------------------
    return "Córdoba"


# =======================
# 4. APLICAR A FLOTA
# =======================

df_flota["localidad_asignada"] = df_flota.apply(
    lambda row: detectar_localidad(row.get("Ámbito", ""), row["Dependencia"]),
    axis=1
)


# =======================
# 5. ANALIZAR CASOS SIN MATCH REAL
# =======================

# Sospechosos = los que quedaron como Córdoba PERO NO son ámbito CAPITAL
df_sospechosos = df_flota[
    (df_flota["localidad_asignada"] == "Córdoba") &
    (df_flota["Ámbito"].str.upper() != "CAPITAL")
]

print("🚨 Dependencias sin coincidencias específicas (EXCLUYENDO CAPITAL):")
print(df_sospechosos["Dependencia"].value_counts().head(50))
print(f"Total sin coincidencia (excluyendo Capital): {len(df_sospechosos)}")

# =======================
# 6. EXPORTAR
# =======================

df_flota.to_excel("./data/output/flota_localidades_asignadas.xlsx", index=False)
print("\n📦 Archivo generado exitosamente.")