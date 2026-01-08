from pathlib import Path
import pandas as pd
from src.georef.localidades import procesar_localidades
#libreria para leer archivos geojson
import geopandas as gpd

INPUT_FLOTA = "./data/output/flota_limpia.xlsx"
GEOJSON_PATH = "./data/input/capa_localidadescensales_2022.geojson"
GEOJSON_PATH_CORDOBA = "./data/input/cordobalatlon.geojson"
OUTPUT_GEO = "./data/output/flota_geo_resumen_localidad.csv"


def preparar_flota_georef(debug: bool = False):
    """
    Ejecuta el pipeline de georreferenciación si no existe el CSV final.
    Devuelve el DataFrame georreferenciado.
    """
    if Path(OUTPUT_GEO).exists():
        return pd.read_csv(OUTPUT_GEO)

    # cargar flota limpia
    df_flota = pd.read_excel(INPUT_FLOTA)

    # ejecutar el motor de matching
    df_localizado, _ = procesar_localidades(
        df_flota,
        GEOJSON_PATH,
        debug=debug
    )

    # preparar resumen por localidad con coordenadas del geojson cordobalatlon.geojson
    df_geo = gpd.read_file(GEOJSON_PATH_CORDOBA)

    # Extraer columnas lon / lat a partir de geometry (lon, lat, z)
    df_geo["lon"] = df_geo.geometry.x
    df_geo["lat"] = df_geo.geometry.y

    # unir por localidad
    df_merge = df_localizado.merge(
        df_geo,
        left_on="localidad_asignada",
        right_on="NAM",
        how="left"
    )

    # armar KPIs necesarios para los mapas
    resumen = (
        df_merge.groupby(
            ["localidad_asignada", "lat", "lon", "NAM_DE", "NAM_PR"]
        ).agg(
            total_um=("Dominio", "count"),
            en_servicio=("Estado", lambda x: (x == "EN SERVICIO").sum()),
            fuera_servicio=("Estado", lambda x: (x != "EN SERVICIO").sum()),
        )
        .reset_index()
    )

    # exportar
    resumen.to_csv(OUTPUT_GEO, index=False)

    return resumen
