
import plotly.express as px
import pandas as pd
import streamlit as st
from components.analytics import mostrar_diagnostico
from components.downloadBtn import descargar_excel, contenedor_panel, cerrar_panel, exportar_excel, exportar_imagen
from components.mapas import crear_mapa_plotly, crear_mapa_pydeck
from pathlib import Path
from src.georef.preparar import preparar_flota_georef

# Constant for the georeferenced CSV
GEO_CSV_PATH = "./data/output/flota_geo_resumen_localidad.csv"

def mostrar_tabs(df, diag, resumen_general, resumen_dg):
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Diagnóstico",
        "📈 Resumen General",
        "🏢 Por Dirección General",
        "🚗 Datos Filtrados",
        "📉 Gráficos",
        "🗺️ mapas ",
    ])

    # ---------------------------------------------------
    # TAB 1: Diagnóstico (ya no está fijo en el dashboard)
    # ---------------------------------------------------
    with tab1:
        mostrar_diagnostico(diag)

    # ---------------------------------------------------
    # TAB 2: Resumen General
    # ---------------------------------------------------

    with tab2:
        st.markdown("### 🚗 Tipos de Vehículos")

        tipos_dict = resumen_general["tipos"]

        resumen_df = (
            pd.DataFrame.from_dict(tipos_dict, orient="index", columns=["Cantidad"])
            .rename_axis("Tipo de Vehículo")
            .reset_index()
        )

        resumen_df = resumen_df.sort_values(by="Cantidad", ascending=False)

        st.dataframe(
            resumen_df,
            width='stretch',
            column_config={
                "Tipo de Vehículo": st.column_config.TextColumn(width="auto"),
                "Cantidad": st.column_config.NumberColumn(width="auto"),
            }
        )

    # ---------------------------------------------------
    # TAB 3: Resumen por Dirección General
    # ---------------------------------------------------
    with tab3:
        st.subheader("🏢 Resumen por Dirección General")
        # convertir dict de resúmenes en DataFrame
        resumen_dg = pd.DataFrame.from_dict(resumen_dg, orient="index")

        # no voy a mostrar tipos y las DireccionGral en las filas de la tabla
        resumen_dg_sin_tipos = resumen_dg.drop(columns=["tipos"])
        
        st.dataframe(resumen_dg_sin_tipos, width='stretch')

    # ---------------------------------------------------
    # TAB 4: Datos filtrados
    # ---------------------------------------------------
    with tab4:
        st.subheader("🚗 Resultados después de aplicar filtros")
        st.dataframe(df, width='stretch')
        descargar_excel(df, "resumen_flotas.xlsx")
    # ---------------------------------------------------
    # TAB 5: Visualización Profesional de Gráficos
    # ---------------------------------------------------
    with tab5:
        st.markdown("<h2 style='text-align:center;'>📊 Visualización General de la Flota (Filtrada)</h2>", unsafe_allow_html=True)

        # ============================
        # KPIs en CARDS
        # ============================
        kpi1, kpi2, kpi3 = st.columns(3)

        total_flota = len(df)
        en_servicio = df[df["Estado"] == "EN SERVICIO"].shape[0]
        fuera_servicio = df[df["Estado"] == "FUERA DE SERVICIO"].shape[0]

        with kpi1:
            st.markdown("""
            <div class='card'>
                <h3>Total Flota</h3>
                <h2>{:,}</h2>
            </div>
            """.format(total_flota), unsafe_allow_html=True)

        with kpi2:
            st.markdown("""
            <div class='card'>
                <h3>En Servicio</h3>
                <h2>{:,}</h2>
            </div>
            """.format(en_servicio), unsafe_allow_html=True)

        with kpi3:
            st.markdown("""
            <div class='card'>
                <h3>Fuera de Servicio</h3>
                <h2>{:,}</h2>
            </div>
            """.format(fuera_servicio), unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ============================
        # CONTENEDOR FULLSCREEN
        # ============================
        with st.container():

            # Panel con estilo
            contenedor_panel("🔷 Cantidad por Tipo de Vehículo")

            # ---------------- DATOS ----------------
            df_estado = (
                df.groupby(["TipoVehiculo", "Estado"])["Dominio"]
                .count()
                .reset_index()
                .rename(columns={"Dominio": "Cantidad"})
            )

            modo = st.radio("Modo de gráfico", ["Superpuestas", "Apiladas"])

            barmode = "group" if modo == "Superpuestas" else "relative"

            fig = px.bar(
                df_estado,
                x="TipoVehiculo",
                y="Cantidad",
                color="Estado",  # hereda colores del tema
                barmode=barmode,
                text_auto=True,
            )

            fig.update_layout(
                height=500,
                margin={"l":10, "r":10, "t":20, "b":20},
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)"
            )

            st.plotly_chart(fig, width='stretch')


            # ---------------- DESCARGAS ----------------
            col1, col2 = st.columns([1, 1])

            with col1:
                st.download_button(
                    label="📥 Descargar Excel",
                    data=exportar_excel(df),
                    file_name="tipos_vehiculos.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    width='stretch'
                )

            with col2:
                st.download_button(
                    label="📸 Descargar gráfico",
                    data=exportar_imagen(fig),
                    file_name="grafico_tipos.png",
                    mime="image/png",
                    width='stretch'
                )


            # Cerrar panel estilizado
            cerrar_panel()

    # ---------------------------------------------------
    # TAB 6: Mapas
    # ---------------------------------------------------

    with tab6:  
        st.subheader("🗺️ Mapa de flota por localidad")

        @st.cache_data
        def cargar_datos_geo():
            """
            Si el archivo existe → lo carga.
            Si NO existe → dispara todo el pipeline de georreferenciación.
            """
            if not Path(GEO_CSV_PATH).exists():
                st.info("🔄 Generando datos georreferenciados...")
                df_geo = preparar_flota_georef(debug=False)
                return df_geo
            else:
                return pd.read_csv(GEO_CSV_PATH)

        try:
            pd_geo = cargar_datos_geo()

            tipo = st.radio(
                "Tipo de mapa:",
                ("PyDeck 3D", "Plotly 2D"),
                horizontal=True
            )

            paleta = st.selectbox(
                "Paleta de colores:",
                ["Viridis", "Inferno", "Turbo", "Plasma", "Blues", "Cividis"]
            )

            if tipo == "PyDeck 3D":
                st.pydeck_chart(crear_mapa_pydeck(pd_geo), use_container_width=True)

            else:
                fig = crear_mapa_plotly(pd_geo, paleta)
                st.plotly_chart(fig, use_container_width=True)

        except Exception as e:
            st.error(f"❌ Error al generar el mapa: {e}")
