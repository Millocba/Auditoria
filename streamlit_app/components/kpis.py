import pandas as pd
import streamlit as st

def mostrar_kpis(df):
    col1, col2, col3, col4, col5, col6 = st.columns(6)

    with col1:
        # vehiculos que no tengan estado 'BAJA'
        sin_baja = df[~df["Estado"].str.upper().str.contains("BAJA")]
        st.metric("Vehículos totales", len(sin_baja))

    with col2:
        percent_operativos = (sin_baja[sin_baja["Estado"] == "EN SERVICIO"].shape[0] / len(sin_baja) * 100)
        st.metric("% Operativos", f"{percent_operativos:.1f}%")

    with col3:
        percent_fuera = (sin_baja[sin_baja["Estado"] == "FUERA DE SERVICIO"].shape[0] / len(sin_baja) * 100)
        st.metric("% Fuera de servicio", f"{percent_fuera:.1f}%")

    with col4:
        if "Año" in sin_baja.columns:
            # promedio de antigüedad
            antiguedad_promedio = sin_baja["Año"].apply(lambda x: 2025 - x if pd.notnull(x) and x > 1900 else None).mean()
            st.metric("Antigüedad promedio", f"{antiguedad_promedio:.1f} años")
        else:
            st.metric("Antigüedad promedio", "N/D")

    with col5:
        st.metric("Capital", sin_baja[sin_baja["Ámbito"] == "CAPITAL"].shape[0])
    
    with col6:
        st.metric("Interior", sin_baja[sin_baja["Ámbito"] == "INTERIOR"].shape[0])
