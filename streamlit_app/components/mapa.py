import pydeck as pdk
import pandas as pd
import streamlit as st

# ==============================
# 1. MAPAS BASE SIN MAPBOX
# ==============================

BASE_MAPS = {
    "Google Satelital": "https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}",
    "Google Híbrido": "https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
    "Google Mapas": "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}",
    "OpenStreetMap": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "ESRI Satelital": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    "ESRI Streets": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    "Stadia Dark": "https://tiles.stadiamaps.com/tiles/alidade_dark/{z}/{x}/{y}.png",
}


def capa_base(url: str):
    """Crea una capa TileLayer usando un URL XYZ."""
    return pdk.Layer(
        "TileLayer",
        data=None,
        tile_size=256,
        min_zoom=0,
        max_zoom=20,
        get_tile_data=url,
    )


# ==============================
# 2. MAPA HEXAGONAL
# ==============================

def crear_mapa_hex(df: pd.DataFrame) -> pdk.Deck:
    """
    Crea un mapa 3D tipo columnas por localidad.
    Requiere columnas: lat, lon, localidad_asignada, total_um, en_servicio, fuera_servicio
    """

    columnas_necesarias = [
        "lat", "lon", "localidad_asignada",
        "total_um", "en_servicio", "fuera_servicio"
    ]
    missing = [c for c in columnas_necesarias if c not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas para el mapa: {missing}")

    df_map = df.dropna(subset=["lat", "lon"]).copy()

    if df_map.empty:
        raise ValueError("El DataFrame no tiene coordenadas válidas.")

    # Vista inicial centrada en Córdoba
    view_state = pdk.ViewState(
        latitude=df_map["lat"].mean(),
        longitude=df_map["lon"].mean(),
        zoom=6.6,
        pitch=50,
        bearing=0,
    )

    # Calcular escala de altura
    max_total = df_map["total_um"].max()
    height_factor = 3000 / max_total if max_total > 0 else 1

    # Capa de columnas 3D
    column_layer = pdk.Layer(
        "ColumnLayer",
        data=df_map,
        get_position="[lon, lat]",
        get_elevation=f"total_um * {height_factor}",
        elevation_scale=80,
        radius=9000,
        extruded=True,
        pickable=True,
        get_fill_color="[40, 180, 255, 200]",
        auto_highlight=True,
    )

    # Tooltip
    tooltip = {
        "html": """
        <b>{localidad_asignada}</b><br/>
        Móviles totales: {total_um}<br/>
        En servicio: {en_servicio}<br/>
        Fuera de servicio: {fuera_servicio}
        """,
        "style": {
            "backgroundColor": "rgba(10,10,15,0.9)",
            "color": "white",
            "fontSize": "13px",
        },
    }

    # Agregar todas las capas
    deck = pdk.Deck(
        map_style=None,  
        initial_view_state=view_state,
        layers=[column_layer],
        tooltip=tooltip,
    )

    return deck
