import io
import pandas as pd
import streamlit as st
import plotly.express as px
from io import BytesIO

def descargar_excel(df, nombre_archivo="export.xlsx"):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    st.download_button(
        label="📥 Descargar en Excel",
        data=buffer.getvalue(),
        file_name=nombre_archivo,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# -------------------------------
# UTILIDADES PRO
# -------------------------------
def exportar_excel(df):
    buffer = BytesIO()
    df.to_excel(buffer, index=False)
    return buffer.getvalue()

def exportar_imagen(fig):
    return fig.to_image(format="png")

def contenedor_panel(titulo):
    st.markdown("<div class='panel'>", unsafe_allow_html=True)
    st.markdown(f"### {titulo}")

def cerrar_panel():
    st.markdown("</div>", unsafe_allow_html=True)


# -------------------------------
# GRAFICO PRO (Overlay ready)
# -------------------------------
def grafico_tipos(df):
    fig = px.bar(
        df,
        x="TipoVehiculo",
        y="Cantidad",
        text_auto=True,
        color="Cantidad",
        title="",
    )

    # Estética PRO
    fig.update_traces(
        textposition="outside",
        marker={"line": {"width": 1, "color": "rgba(255,255,255,0.4)"}},
        opacity=0.90
    )

    fig.update_layout(
        height=500,
        margin={"l": 20, "r": 20, "t": 30, "b": 20},
        xaxis_title="",
        yaxis_title="Cantidad",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font={"size":13},
    )

    # Tooltip PRO
    fig.update_traces(
        hovertemplate="<b>%{x}</b><br>Cantidad: %{y}<extra></extra>"
    )

    return fig
