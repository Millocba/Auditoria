import streamlit as st
import pandas as pd

def mostrar_diagnostico(diag):
    st.subheader("🔍 Diagnóstico del Dataset")

    # -----------------------------
    # TARJETAS PRINCIPALES
    # -----------------------------
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Filas totales", diag["cantidad_filas"])

    with col2:
        st.metric("Columnas totales", diag["cantidad_columnas"])

    with col3:
        st.metric("Duplicados", diag["duplicados"])

    st.markdown("---")

    # --------------------------------------
    # TIPOS DE DATOS
    # --------------------------------------
    with st.expander("📑 Tipos de datos detectados"):
        tipos_df = pd.DataFrame(
            list(diag["tipos_datos"].items()), 
            columns=["Columna", "Tipo"]
        )
        st.dataframe(tipos_df, width='stretch')

    # --------------------------------------
    # NULOS POR COLUMNA
    # --------------------------------------
    with st.expander("🚨 Columnas con valores nulos"):
        nulos_df = pd.DataFrame(
            list(diag["nulos_por_columna"].items()),
            columns=["Columna", "Cantidad de nulos"]
        )
        st.dataframe(nulos_df, width='stretch')

    # --------------------------------------
    # MUESTRAS DE VALORES ÚNICOS
    # --------------------------------------
    with st.expander("🔠 Ejemplos de valores únicos"):
        # Convertir dict en tabla (columna → lista de ejemplos)
        unicos_df = pd.DataFrame(
            [(col, ", ".join(map(str, vals)) if isinstance(vals, list) else vals)
             for col, vals in diag["muestras_valores_unicos"].items()],
            columns=["Columna", "Valores únicos (muestra)"]
        )
        st.dataframe(unicos_df, width='stretch')

    st.markdown("---")

    st.info("ℹ️ Diagnóstico generado automáticamente a partir del pipeline.")
