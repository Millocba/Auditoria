import pandas as pd
import plotly.express as px
import pydeck as pdk


# ==========================================================
# 1) MAPA 3D – Ya funcionando (lo dejo igual)
# ==========================================================
def crear_mapa_pydeck(df_map: pd.DataFrame) -> pdk.Deck:

    view_state = pdk.ViewState(
        latitude=df_map['lat'].mean(),
        longitude=df_map['lon'].mean(),
        zoom=6.5,
        pitch=50,
    )

    max_total = df_map['total_um'].max()
    height_factor = 3000 / max_total if max_total else 50

    column_layer = pdk.Layer(
        "ColumnLayer",
        data=df_map,
        get_position="[lon, lat]",
        get_elevation=f"total_um * {height_factor}",
        elevation_scale=100,
        radius=8000,
        extruded=True,
        pickable=True,
        get_fill_color="[40, 180, 255, 200]",
        auto_highlight=True,
    )

    tooltip = {
        "html": """
            <b>{localidad_asignada}</b><br/>
            Total móviles: {total_um}<br/>
            En servicio: {en_servicio}<br/>
            Fuera de servicio: {fuera_servicio}
        """,
        "style": {"color": "white"}
    }

    return pdk.Deck(
        map_style=None,
        initial_view_state=view_state,
        layers=[column_layer],
        tooltip=tooltip,
    )



# ==========================================================
# 2) MAPA 2D – PLOTLY (Reemplaza Folium y Leafmap)
# ==========================================================
def crear_mapa_plotly(df_map: pd.DataFrame, paleta):
    """
    Mapa 2D profesional usando Plotly + OpenStreetMap
    - círculos escalados
    - hover con datos
    - zoom suave sin recargar
    """

    df = df_map.dropna(subset=['lat', 'lon']).copy()

    max_total = df["total_um"].max()
    df["size"] = (df["total_um"] / max_total) * 40 + 1   # círculo entre 1 y 50 px

    fig = px.scatter_mapbox(
        df,
        lat="lat",
        lon="lon",
        size="size",
        size_max=50,
        color="total_um",
        color_continuous_scale=paleta,
        hover_name="localidad_asignada",
        hover_data={
            "total_um": True,
            "en_servicio": True,
            "fuera_servicio": True,
            "lat": False,
            "lon": False,
            "size": False,
        },
        zoom=6.4,
        height=750,
    )
    fig.update_layout(
        mapbox_style="open-street-map",
        margin={"l":0, "r":0, "t":0, "b":0},
        coloraxis_colorbar={
        "title":"Móviles<br>totales",
        },
    )

    return fig
