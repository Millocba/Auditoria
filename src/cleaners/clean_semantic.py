# src/cleaners/clean_semantic.py
import pandas as pd

# ================================
# 1. NORMALIZACIÓN DE CATEGORÍAS
# ================================
def normalizar_categorias(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # --- COLOR ---
    colores_validos = {
        "BLANCO", "NEGRO", "AZUL", "GRIS", "ROJO", "VERDE",
        "REGLAMENTARIO", "POLICIAL"
    }

    df["Color"] = (
        df["Color"]
        .astype(str)
        .str.upper()
        .str.strip()
    )
    df.loc[~df["Color"].isin(colores_validos), "Color"] = "DESCONOCIDO"

    # --- IDENTIFICABLE ---
    df["Identificable"] = df["Identificable"].str.upper().str.strip()

    # --- TIPO VEHÍCULO ---
    df["TipoVehiculo"] = df["TipoVehiculo"].str.upper().str.strip()

    # --- MARCA / MODELO ---
    df["Marca"] = df["Marca"].str.upper().str.strip()
    df["Modelo"] = df["Modelo"].str.upper().str.strip()

    # --- PROCEDENCIA ---
    df["Procedencia"] = (
        df["Procedencia"]
        .astype(str)
        .str.upper()
        .str.strip()
        .replace({"NAN": "NO INFORMADO"})
    )

    # --- ESTADO ---
    mapa_estado = {
        "EN SERVICIO": "EN SERVICIO",
        "FUERA DE SERVICIO": "FUERA DE SERVICIO",
        "TRAMITE EN BAJA": "TRÁMITE EN BAJA",
        "TRÁMITE EN BAJA": "TRÁMITE EN BAJA"
    }

    df["Estado"] = (
        df["Estado"]
        .astype(str)
        .str.upper()
        .str.strip()
        .replace(mapa_estado)
    )

    # --- SUBESTADO ---
    df["SubEstado"] = (
        df["SubEstado"]
        .astype(str)
        .str.upper()
        .str.strip()
        .replace({"NAN": "NO ESPECIFICADO"})
    )

    # --- DEPENDENCIAS ---
    df["Dependencia"] = df["Dependencia"].str.upper().str.strip()
    df["DireccionGral"] = df["DireccionGral"].str.upper().str.strip()

    return df


# ================================
# 2. CONVERSIÓN DE TIPOS
# ================================
def convertir_tipos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # DNI como texto
    df["RetiraDni"] = df["RetiraDni"].astype(str).str.strip()

    # NumeroTarjeta y NumeroContrato como string sin notación científica
    df["NumeroTarjeta"] = df["NumeroTarjeta"].astype(str).str.strip()
    df["NumeroContrato"] = df["NumeroContrato"].astype(str).str.strip()

    # Fechas
    df["FechaHastaExcepcionOdometro"] = pd.to_datetime(
        df["FechaHastaExcepcionOdometro"], 
        format="%d/%m/%Y",
        errors="coerce"
    )

    return df


# ================================
# 3. IMPUTACIÓN DE NULOS
# ================================
def imputar_nulos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["Color"] = df["Color"].fillna("DESCONOCIDO")
    df["Procedencia"] = df["Procedencia"].fillna("NO INFORMADO")
    df["SubEstado"] = df["SubEstado"].fillna("NO ESPECIFICADO")
    df["Estado"] = df["Estado"].fillna("SIN ESTADO")

    # NumeroChasis y NumeroMotor → NO se imputan.
    # Dependencia y Dirección → NO se imputan.

    return df

def agregar_ambito(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    interior_list = ("SUBJEFATURA INTERIOR",
                "DIRECCION GRAL. DEPARTAMENTALES SUR",
                "DIRECCION GRAL. DEPARTAMENTALES NORTE",
                "DIRECCION GRAL. DE POLICIA CAMINERA",
                "DIRECCION GRAL. DE PATRULLA RURAL")
    
    #añadir columna "Ámbito"
    df["Ámbito"] = df["DireccionGral"].apply(lambda x: "INTERIOR" if x.upper() in interior_list else "CAPITAL")
    return df


# ================================
# 4. ORQUESTADOR DE LIMPIEZA
# ================================
def limpieza_semantica(df: pd.DataFrame) -> pd.DataFrame:
    print("🔧 Aplicando limpieza semántica...")
    df = normalizar_categorias(df)
    df = convertir_tipos(df)
    df = imputar_nulos(df)
    df = agregar_ambito(df)
    print("✅ Limpieza semántica completada.")
    return df
