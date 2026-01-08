import folium
from folium.plugins import Fullscreen
from streamlit_folium import st_folium


def crear_mapa_folium(df):
    """
    Crea un mapa Folium con círculos proporcionales a la cantidad de móviles.
    Requiere las columnas:
    - lat, lon
    - localidad_asignada
    - total_um
    - en_servicio
    - fuera_servicio
    """

    df_map = df.dropna(subset=["lat", "lon"]).copy()
    if df_map.empty:
        raise ValueError("No hay coordenadas válidas para construir el mapa.")

    # Centro: promedio de coordenadas
    lat_c = df_map["lat"].mean()
    lon_c = df_map["lon"].mean()

    # Crear mapa
    m = folium.Map(location=[lat_c, lon_c], zoom_start=7, control_scale=True)

    # ----------------------
    # Basemaps
    # ----------------------
    folium.TileLayer("OpenStreetMap", name="OSM").add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        name="Satélite ESRI",
        attr="ESRI"
    ).add_to(m)
    folium.TileLayer("CartoDB dark_matter", name="Carto Dark").add_to(m)

    # Pantalla completa
    Fullscreen().add_to(m)

    # ----------------------
    # Marcadores
    # ----------------------
    max_val = df_map["total_um"].max()

    for _, row in df_map.iterrows():

        # Normalizamos radios entre 5 y 30 px
        if max_val > 0:
            radio = 5 + (row["total_um"] / max_val) * 25
        else:
            radio = 5

        tooltip = f"{row['localidad_asignada']} — {row['total_um']} móviles"

        popup_html = f"""
        <b>{row['localidad_asignada']}</b><br>
        Móviles totales: {row['total_um']}<br>
        En servicio: {row['en_servicio']}<br>
        Fuera de servicio: {row['fuera_servicio']}
        """

        folium.CircleMarker(
            location=[row["lat"], row["lon"]],
            radius=radio,
            color="#0080ff",
            fill=True,
            fill_color="#29aaff",
            fill_opacity=0.7,
            tooltip=tooltip,
            popup=folium.Popup(popup_html, max_width=300)
        ).add_to(m)

    # Selector de capas (basemaps)
    folium.LayerControl().add_to(m)

    return m
