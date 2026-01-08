import sys
import os
from pathlib import Path

# Ajustar PATH para poder importar desde src/
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(BASE_DIR)

import pandas as pd
import streamlit as st

# Importar funciones del proyecto
from src.pipeline.run_pipeline import procesar_dataset_y_guardar, OUTPUT_DATASET
from src.analytics.summary import generar_resumen_flotas, resumen_por_direccion_general
from src.cleaners.clean_initial import analisis_inicial

# Importar componentes
from components.loader import cargar_dataset
from components.kpis import mostrar_kpis
from components.filtros import aplicar_filtros_sidebar
from components.tabs import mostrar_tabs

# -----------------------------
# CARGAR ESTILOS CSS
# -----------------------------

def cargar_css(path: str):
    """Inyecta CSS personalizado en Streamlit."""
    try:
        with open(path) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Error cargando CSS: {e}")


# -----------------------------
# CONFIG STREAMLIT
# -----------------------------
st.set_page_config(
    page_title="Dashboard Flota Policial",
    layout="wide"
)

# titulo en el header de la app
st.title("🚓 Dashboard de Análisis de Flota Vehicular Policial")


# ----------- Selección de tema en sidebar -----------
st.sidebar.subheader("🎨 Selector de Tema")

temas = {
    "Cyberpunk": "./streamlit_app/styles/cyberpunk.css",
    "Azul Oscuro Policial": "./streamlit_app/styles/dark_blue.css",
    "Militar / Policía": "./streamlit_app/styles/military_police.css",
    "Claro Profesional": "./streamlit_app/styles/light_clean.css",
}

tema_seleccionado = st.sidebar.selectbox("Elegir estilo visual:", list(temas.keys()))

# Cargar CSS elegido
cargar_css(temas[tema_seleccionado])


# -----------------------------
# CARGA DEL DATASET
# -----------------------------
df_raw = cargar_dataset(OUTPUT_DATASET, procesar_dataset_y_guardar)

# quito el estado 'BAJA' para el análisis
# esto ya se hace en la normalización, pero lo dejo aquí por si acaso
df_raw = df_raw[~df_raw["Estado"].str.upper().str.contains("BAJA")]

# -----------------------------
# KPIs
# -----------------------------
mostrar_kpis(df_raw)

# -----------------------------
# ANALÍTICA
# -----------------------------
with st.spinner("Analizando datos..."):
    diag = analisis_inicial(df_raw)
    resumen_general = generar_resumen_flotas(df_raw)
    resumen_dg = resumen_por_direccion_general(df_raw)

# -----------------------------
# SIDEBAR FILTROS
# -----------------------------
df_filtrado = aplicar_filtros_sidebar(df_raw)

# -----------------------------
# TABS
# -----------------------------
mostrar_tabs(df_filtrado, diag, resumen_general, resumen_dg)
