from pathlib import Path

import subprocess
import geopandas as gpd
import pandas as pd
import pydeck as pdk
import unidecode


# ==========================
# RUTAS / CONSTANTES
# ==========================

INPUT_FLOTA = Path("data/output/flota_localidades_asignadas.xlsx")
INPUT_GEO = Path("data/input/cordobalatlon.geojson")

OUTPUT_DIR = Path("data/output")
OUTPUT_PUNTOS_XLSX = OUTPUT_DIR / "flota_geo_puntos.xlsx"
OUTPUT_PUNTOS_CSV = OUTPUT_DIR / "flota_geo_puntos.csv"
OUTPUT_RESUMEN_XLSX = OUTPUT_DIR / "flota_geo_resumen_localidad.xlsx"
OUTPUT_RESUMEN_CSV = OUTPUT_DIR / "flota_geo_resumen_localidad.csv"


def norm(texto: str) -> str:
    """Normaliza texto para poder hacer joins robustos."""
    return unidecode.unidecode(str(texto).upper().strip())


# ==========================
# 1. PREPARAR DATA GEOREFERENCIADA
# ==========================

def preparar_flota_georef():
    """
    Carga:
      - flota_localidades_asignadas.xlsx
      - cordobalatlon.geojson

    Une por localidad_asignada ↔ NAM (normalizado),
    genera:
      - df_flota_geo: un registro por móvil con lat/lon
      - df_resumen_localidad: agregados por localidad

    Exporta ambos a Excel/CSV y retorna un dict:
      {
        "flota_geo": df_flota_geo,
        "resumen_localidad": df_resumen_localidad
      }
    """

    print("📥 Cargando flota y geojson...")
    if not INPUT_FLOTA.exists():
        # llamo a procesar_flota.py para generar el excel
        procesar_flota_path = Path("src/data_processing/procesar_flota.py")
        if procesar_flota_path.exists():
            subprocess.run(["python", str(procesar_flota_path)])

        raise FileNotFoundError(f"No se encontró el Excel de flota: {INPUT_FLOTA}")

    if not INPUT_GEO.exists():
        raise FileNotFoundError(f"No se encontró el GeoJSON: {INPUT_GEO}")

    df_flota = pd.read_excel(INPUT_FLOTA)
    gdf_loc = gpd.read_file(INPUT_GEO)

    # Normalizar claves para join
    df_flota["localidad_norm"] = df_flota["localidad_asignada"].apply(norm)
    gdf_loc["NAM_norm"] = gdf_loc["NAM"].apply(norm)

    # Merge flota ↔ centroides
    print("🔗 Uniendo flota con centroides de localidades...")
    df_flota_geo = df_flota.merge(
        gdf_loc[["NAM", "NAM_norm", "NAM_DE", "NAM_PR", "geometry"]],
        left_on="localidad_norm",
        right_on="NAM_norm",
        how="left",
    )

    # Extraer lat/lon desde geometry (asumo EPSG:4326)
    print("📐 Extrayendo lat/lon...")
    gdf = gpd.GeoDataFrame(df_flota_geo, geometry="geometry")

    # Si el geojson no está en 4326, ajustá el to_crs
    if gdf.crs and gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(epsg=4326)

    gdf["lon"] = gdf.geometry.x
    gdf["lat"] = gdf.geometry.y

    # Campos “limpios” para exportar puntos
    columnas_export = [
        "Matricula",
        "Dominio",
        "Dependencia",
        "Identificable",
        "TipoVehiculo",
        "Marca",
        "Modelo",
        "Color",
        "Año",
        "Procedencia",
        "TipoCombustible",
        "CapacidadTanque",
        "ExcepcionOdometro",
        "NumeroTarjeta",
        "NumeroContrato",
        "LimiteSaldo",
        "LimiteLitros",
        "Estado",
        "SubEstado",
        "DireccionGral",
        "Ámbito",
        "localidad_asignada",
        "NAM_DE",   # Departamento INDEC
        "NAM_PR",   # Provincia (Córdoba)
        "lat",
        "lon",
    ]

    # Respetar solo las columnas que existan
    columnas_export = [c for c in columnas_export if c in gdf.columns]
    flota_puntos = gdf[columnas_export].copy()

    # ======================
    # RESUMEN POR LOCALIDAD
    # ======================
    print("📊 Generando resumen por localidad...")

    # Totales por estado
    def _es_en_servicio(x):
        return str(x).upper().strip() == "EN SERVICIO"

    def _es_fuera_servicio(x):
        return str(x).upper().strip() == "FUERA DE SERVICIO"

    def _es_tramite_baja(x):
        return "TRÁMITE EN BAJA" in str(x).upper() or "TRAMITE EN BAJA" in str(x).upper()

    flota_puntos["es_en_servicio"] = flota_puntos["Estado"].apply(_es_en_servicio)
    flota_puntos["es_fuera_servicio"] = flota_puntos["Estado"].apply(_es_fuera_servicio)
    flota_puntos["es_tramite_baja"] = flota_puntos["Estado"].apply(_es_tramite_baja)

    # Agregados básicos por localidad
    agrupadores = [
        "localidad_asignada",
        "NAM_DE",
        "NAM_PR",
        "lat",
        "lon",
    ]

    resumen_base = (
        flota_puntos.groupby(agrupadores, dropna=False)
        .agg(
            total_um=("Matricula", "count"),
            en_servicio=("es_en_servicio", "sum"),
            fuera_servicio=("es_fuera_servicio", "sum"),
            tramite_baja=("es_tramite_baja", "sum"),
        )
        .reset_index()
    )

    # Agregar detalle por tipo de vehículo (columnas dinámicas)
    tipos = (
        flota_puntos.groupby(["localidad_asignada", "TipoVehiculo"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )

    resumen_localidad = resumen_base.merge(
        tipos, on="localidad_asignada", how="left"
    ).fillna(0)

    # Porcentajes útiles para mapa
    resumen_localidad["porc_en_servicio"] = (
        resumen_localidad["en_servicio"] / resumen_localidad["total_um"] * 100
    ).round(1)

    resumen_localidad["porc_fuera_servicio"] = (
        resumen_localidad["fuera_servicio"] / resumen_localidad["total_um"] * 100
    ).round(1)

    # ======================
    # EXPORTAR A EXCEL / CSV
    # ======================
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"💾 Exportando puntos a: {OUTPUT_PUNTOS_XLSX} / {OUTPUT_PUNTOS_CSV}")
    flota_puntos.to_excel(OUTPUT_PUNTOS_XLSX, index=False)
    flota_puntos.to_csv(OUTPUT_PUNTOS_CSV, index=False, encoding="utf-8-sig")

    print(f"💾 Exportando resumen a: {OUTPUT_RESUMEN_XLSX} / {OUTPUT_RESUMEN_CSV}")
    resumen_localidad.to_excel(OUTPUT_RESUMEN_XLSX, index=False)
    resumen_localidad.to_csv(OUTPUT_RESUMEN_CSV, index=False, encoding="utf-8-sig")

    print("✅ Datos georreferenciados generados correctamente.")

    return {
        "flota_geo": flota_puntos,
        "resumen_localidad": resumen_localidad,
    }



if __name__ == "__main__":
    data = preparar_flota_georef()
    print("🗺️ Archivos con geolocalización creados")
