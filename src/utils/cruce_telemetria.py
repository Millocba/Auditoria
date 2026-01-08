from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import pandas as pd
import re
import unicodedata
from datetime import datetime


# =========================
# Helpers de normalización
# =========================
def _norm_unicode(x: str) -> str:
    return unicodedata.normalize("NFKC", str(x)).replace("\u00A0", " ")

def norm_key(series: pd.Series) -> pd.Series:
    """A-Z0-9, sin separadores, en mayúsculas."""
    s = series.astype(str).map(_norm_unicode).str.strip().str.upper()
    s = s.str.replace(r"[^A-Z0-9]", "", regex=True)
    s = s.replace({"NAN": "", "NONE": "", "NULL": ""})
    return s

def extract_first_number(series: pd.Series) -> pd.Series:
    """Extrae el primer bloque numérico (ej: '9326 (RESGUARDO)' -> '9326')."""
    return series.astype(str).str.extract(r"(\d+)", expand=False).fillna("")

def digits_only(series: pd.Series) -> pd.Series:
    return series.astype(str).str.replace(r"\D", "", regex=True).fillna("")

def dominio_es_invalido(series: pd.Series) -> pd.Series:
    """
    Detecta placeholders típicos: S/D, SD, S/DOMINIO, SIN DOMINIO, etc.
    (ampliable).
    """
    s = series.astype(str).map(_norm_unicode).str.strip().str.upper()
    # si está vacío o contiene SD / S/D / SIN DOMINIO / S DOMINIO
    return (
        s.eq("") |
        s.str.contains(r"\bS\s*/?\s*D\b", regex=True, na=False) |
        s.str.contains(r"SIN\s*DOMINIO", regex=True, na=False) |
        s.str.contains(r"S\s*/?\s*DOMINIO", regex=True, na=False)
    )

def last_n_digits_from_text(series: pd.Series, n: int = 7) -> pd.Series:
    """Toma todos los dígitos del texto y devuelve los últimos n."""
    d = digits_only(series)
    return d.str[-n:]


# =========================
# Parser robusto de fecha ES
# =========================
_MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}
_RX_FECHA_ES = re.compile(
    r"(?P<dow>[a-záéíóúñ]+,\s*)?(?P<d>\d{1,2})\s+de\s+(?P<m>[a-záéíóúñ]+)\s+de\s+(?P<y>\d{4})\s+(?P<t>\d{2}:\d{2}:\d{2})",
    re.IGNORECASE
)

def parse_fecha_es_series(raw: pd.Series) -> pd.Series:
    """
    Soporta:
    - 'miércoles, 26 de noviembre de 2025 12:56:19'
    - '26 de noviembre de 2025 12:56:19'
    """
    def _one(v: str):
        txt = _norm_unicode(v).strip().lower()
        m = _RX_FECHA_ES.search(txt)
        if not m:
            return pd.NaT
        d = int(m.group("d"))
        mes_txt = unicodedata.normalize("NFKD", m.group("m")).encode("ascii", "ignore").decode("ascii")
        mes = _MESES.get(mes_txt, None)
        if mes is None:
            return pd.NaT
        y = int(m.group("y"))
        t = m.group("t")
        return pd.to_datetime(f"{y:04d}-{mes:02d}-{d:02d} {t}", errors="coerce")
    return raw.astype(str).map(_one)


# =========================
# Config + Lectura
# =========================
@dataclass
class Config:
    # Flota
    col_matricula_flota: str = "Matricula"
    col_dominio_flota: str = "Dominio"
    col_motor_flota: str = "NumeroMotor"

    # Telemetría
    col_alias_tel: str = "Alias"
    col_placa_tel: str = "Placa"
    col_imei_tel: str = "IMEI"
    col_msisdn_tel: str = "MSISDN"
    col_fecha_tel: str = "Hora de última transmisión"

    motor_last_n: int = 7


def leer_flota(path: str | Path, cfg: Config = Config()) -> pd.DataFrame:
    df = pd.read_excel(path, engine="openpyxl").copy()

    # llaves
    df["matricula_num"] = extract_first_number(df[cfg.col_matricula_flota])
    df["dominio_norm"] = norm_key(df[cfg.col_dominio_flota])
    df["dominio_invalido"] = dominio_es_invalido(df[cfg.col_dominio_flota])

    motor_digits = digits_only(df[cfg.col_motor_flota])
    df["motor_digits"] = motor_digits
    df["motor_lastN"] = motor_digits.str[-cfg.motor_last_n:]

    return df


def leer_telemetria(path: str | Path, cfg: Config = Config()) -> pd.DataFrame:
    df = pd.read_excel(path, engine="openpyxl").copy()

    # fecha (robusta)
    raw = df[cfg.col_fecha_tel].astype(str).str.strip()
    dt = parse_fecha_es_series(raw)

    # fallback si viniera en formato distinto
    if dt.notna().sum() == 0:
        dt = pd.to_datetime(raw, errors="coerce", dayfirst=True)

    df["fecha_tx"] = dt
    df = df.dropna(subset=["fecha_tx"]).copy()

    # llaves telemetría
    df["placa_norm"] = norm_key(df[cfg.col_placa_tel])
    df["alias_norm"] = norm_key(df[cfg.col_alias_tel])
    df["alias_num"] = extract_first_number(df[cfg.col_alias_tel])

    # para match de motor: últimos N dígitos desde alias (y también desde placa por si viniera numérico)
    df["alias_lastN"] = df["alias_num"].astype(str).str[-cfg.motor_last_n:]
    df["placa_lastN"] = last_n_digits_from_text(df[cfg.col_placa_tel], n=cfg.motor_last_n)

    return df


# =========================
# Clasificación de Alias
# =========================
def clasificar_alias(df_tel: pd.DataFrame, df_flota: pd.DataFrame, cfg: Config = Config()) -> pd.DataFrame:
    """
    Determinista:
    - ALIAS_MATRICULA: alias_num existe en flota.matricula_num
    - ALIAS_MOTOR: alias_lastN existe en flota.motor_lastN
    - NUMERO_DESCONOCIDO / SIN_NUMERO: auditoría
    """
    tel = df_tel.copy()

    matriculas = set(df_flota["matricula_num"].dropna().astype(str))
    motores = set(df_flota["motor_lastN"].dropna().astype(str))

    def _tipo(row) -> str:
        n = str(row.get("alias_num", "") or "")
        if n == "" or n.lower() in ("nan", "none"):
            return "SIN_NUMERO"
        if n in matriculas:
            return "ALIAS_MATRICULA"
        lastn = str(row.get("alias_lastN", "") or "")
        if lastn in motores and lastn != "":
            return "ALIAS_MOTOR"
        return "NUMERO_DESCONOCIDO"

    tel["alias_tipo"] = tel.apply(_tipo, axis=1)

    return tel


# =========================
# Construcción de “tabla dispositivos”
# =========================
def _join_unique(x: pd.Series) -> str:
    vals = [str(v) for v in x if pd.notna(v) and str(v).strip() not in ("", "nan", "None")]
    return ", ".join(sorted(set(vals)))

def construir_dispositivos_por_matricula(df_tel: pd.DataFrame, cfg: Config = Config()) -> pd.DataFrame:
    t = df_tel[df_tel["alias_tipo"] == "ALIAS_MATRICULA"].copy()
    # 1 fila por matrícula (móvil)
    g = (
        t.groupby("alias_num", as_index=False)
        .agg(
            cant_dispositivos=(cfg.col_imei_tel, "nunique"),
            ultima_tx=("fecha_tx", "max"),
            imeis=(cfg.col_imei_tel, _join_unique),
            msisdns=(cfg.col_msisdn_tel, _join_unique),
            placas=(cfg.col_placa_tel, _join_unique),
            alias=(cfg.col_alias_tel, _join_unique),
        )
        .rename(columns={"alias_num": "matricula_num"})
    )
    g["fuente_match"] = "MATRICULA( Alias )"
    return g

def construir_dispositivos_por_motor(df_tel: pd.DataFrame, cfg: Config = Config()) -> pd.DataFrame:
    t = df_tel[df_tel["alias_tipo"] == "ALIAS_MOTOR"].copy()
    # clave motor por alias_lastN
    g = (
        t.groupby("alias_lastN", as_index=False)
        .agg(
            cant_dispositivos=(cfg.col_imei_tel, "nunique"),
            ultima_tx=("fecha_tx", "max"),
            imeis=(cfg.col_imei_tel, _join_unique),
            msisdns=(cfg.col_msisdn_tel, _join_unique),
            placas=(cfg.col_placa_tel, _join_unique),
            alias=(cfg.col_alias_tel, _join_unique),
        )
        .rename(columns={"alias_lastN": "motor_lastN"})
    )
    g["fuente_match"] = f"MOTOR_LAST{cfg.motor_last_n}( Alias )"
    return g


# =========================
# Enriquecimiento flota
# =========================
def enriquecer_flota(df_flota: pd.DataFrame, disp_mat: pd.DataFrame, disp_motor: pd.DataFrame, cfg: Config = Config()) -> pd.DataFrame:
    out = df_flota.copy()

    # 1) match por matrícula
    out = out.merge(disp_mat, how="left", on="matricula_num", suffixes=("", "_tel"))

    # 2) match por motor SOLO donde no matcheó por matrícula
    faltan = out["ultima_tx"].isna()
    if faltan.any():
        tmp = out.loc[faltan].merge(disp_motor, how="left", on="motor_lastN", suffixes=("", "_m"))
        # “promover” columnas _m hacia las principales si estaban vacías
        for col in ["cant_dispositivos", "ultima_tx", "imeis", "msisdns", "placas", "alias", "fuente_match"]:
            col_m = f"{col}_m"
            if col_m in tmp.columns:
                out.loc[faltan, col] = out.loc[faltan, col].where(out.loc[faltan, col].notna(), tmp[col_m].values)

    out["tiene_telemetria"] = out["ultima_tx"].notna()

    # alertas útiles
    out["alerta_2_dispositivos"] = out["cant_dispositivos"].fillna(0).astype(int).ge(2)

    return out


# =========================
# Auditorías específicas que pediste
# =========================
def investigar_sd_y_alias_motor(df_flota: pd.DataFrame, df_tel: pd.DataFrame, cfg: Config = Config()) -> dict[str, pd.DataFrame]:
    flota_sd = df_flota[df_flota["dominio_invalido"] == True].copy()

    tel_alias_motor = df_tel[df_tel["alias_tipo"] == "ALIAS_MOTOR"].copy()
    tel_num_desconocido = df_tel[df_tel["alias_tipo"] == "NUMERO_DESCONOCIDO"].copy()

    disp_motor = construir_dispositivos_por_motor(df_tel, cfg=cfg)

    cruces_sd_motor = flota_sd.merge(
        disp_motor,
        how="left",
        on="motor_lastN",
        suffixes=("", "_tel")
    )

    # localizar columna de última tx (por si quedó con sufijo)
    col_ultima = None
    for c in ["ultima_tx", "ultima_tx_tel", "ultima_tx_x", "ultima_tx_y"]:
        if c in cruces_sd_motor.columns:
            col_ultima = c
            break

    if col_ultima is None:
        # diagnóstico: te deja ver qué columnas hay
        raise KeyError(f"No se encontró columna de última transmisión en cruces_sd_motor. Columnas: {list(cruces_sd_motor.columns)}")

    cruces_sd_motor["tiene_match_motor"] = cruces_sd_motor[col_ultima].notna()

    return {
        "flota_sd": flota_sd,
        "tel_alias_motor": tel_alias_motor,
        "tel_num_desconocido": tel_num_desconocido,
        "cruces_sd_motor": cruces_sd_motor,
    }

# =========================
# Resumen numérico (para validación)
# =========================
def resumen_numerico(df_flota: pd.DataFrame, df_tel: pd.DataFrame, disp_mat: pd.DataFrame, disp_motor: pd.DataFrame) -> dict:
    return {
        "flota_filas": int(len(df_flota)),
        "flota_matriculas_unicas": int(df_flota["matricula_num"].nunique()),
        "flota_dominios_invalidos": int(df_flota["dominio_invalido"].sum()),

        "telemetria_filas_validas": int(len(df_tel)),
        "telemetria_alias_tipo": df_tel["alias_tipo"].value_counts().to_dict(),

        "moviles_con_disp_por_matricula": int(disp_mat["matricula_num"].nunique()),
        "claves_motor_con_disp": int(disp_motor["motor_lastN"].nunique()),

        "flota_con_telemetria_estimada": int(df_flota["matricula_num"].isin(set(disp_mat["matricula_num"])).sum())
    }


# =========================
# Export seguro (evita PermissionError)
# =========================
def to_excel_safe(path: str | Path, write_fn):
    """
    write_fn(writer) debe escribir hojas.
    Si el archivo está abierto, crea uno alternativo con sufijo LOCKED timestamp.
    """
    path = Path(path)
    try:
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            write_fn(writer)
        return path
    except PermissionError:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        alt = path.with_name(f"{path.stem}_LOCKED_{stamp}{path.suffix}")
        with pd.ExcelWriter(alt, engine="openpyxl") as writer:
            write_fn(writer)
        return alt
