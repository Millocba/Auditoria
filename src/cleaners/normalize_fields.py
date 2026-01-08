import pandas as pd
import unidecode

def normalizar_texto(valor):
    if pd.isna(valor):
        return None
    valor = str(valor).strip().upper()
    valor = unidecode.unidecode(valor)
    return valor if valor else None


def normalizar_combustible(valor):
    v = normalizar_texto(valor)
    if not v:
        return None

    combustibles = {
        "NAFTA": ["NAFTA", "GASOLINA", "SUPER", "ESSENCE"],
        "DIESEL": ["DIESEL", "GASOIL", "TDI", "DIEZEL"],
        "GNC": ["GNC", "GAS"],
        "ELECTRICO": ["ELECTRICO", "EV"],
        "HIBRIDO": ["HIBRIDO", "HYBRID"]
    }

    for key, sinonimos in combustibles.items():
        if any(s in v for s in sinonimos):
            return key

    return v  # Retorno sin normalizar si no coincide


def normalizar_tipo_vehiculo(valor):
    v = normalizar_texto(valor)
    if not v:
        return None

    mapping = {
        "AUTOMOVIL": ["AUTO", "AUTOMOVIL", "SEDAN", "COUPE"],
        "PICKUP": ["PICK UP", "PICKUP", "CAMIONETA", "P-UP"],
        "MOTOCICLETA": ["MOTO", "MOTOCICLETA"]
    }

    for key, sinonimos in mapping.items():
        if any(s in v for s in sinonimos):
            return key

    return v


def normalizar_transmision(valor):
    v = normalizar_texto(valor)
    if not v:
        return None

    if v in ["M", "MAN", "MANUAL"]:
        return "MANUAL"
    if v in ["AUT", "AUTOMATICA", "A/T"]:
        return "AUTOMATICA"

    return v


def normalizar_fila(row):
    row["marca_norm"] = normalizar_texto(row.get("marca"))
    row["modelo_norm"] = normalizar_texto(row.get("modelo"))
    row["version_norm"] = normalizar_texto(row.get("version"))
    row["combustible_norm"] = normalizar_combustible(row.get("combustible"))
    row["tipo_norm"] = normalizar_tipo_vehiculo(row.get("tipo"))
    row["transmision_norm"] = normalizar_transmision(row.get("transmision"))
    return row


def normalizar_dataset(df: pd.DataFrame) -> pd.DataFrame:
    print("🔧 Normalizando campos semánticos...")
    df = df.apply(normalizar_fila, axis=1)
    print("✅ Normalización completada.")
    # vehiculos que no tengan estado 'BAJA'
    sin_baja = df[~df["Estado"].str.upper().str.contains("BAJA")]
    return sin_baja
