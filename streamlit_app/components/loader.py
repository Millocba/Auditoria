import pandas as pd
import streamlit as st
import time

def mensaje_temporal(tipo, texto, segundos=1.5):
    """Muestra un mensaje temporario que desaparece luego de X segundos."""
    cont = st.empty()
    
    if tipo == "success":
        cont.success(texto)
    elif tipo == "warning":
        cont.warning(texto)
    elif tipo == "error":
        cont.error(texto)
    else:
        cont.info(texto)

    time.sleep(segundos)
    cont.empty()


def cargar_dataset(output_path, procesar_fn):
    """Carga dataset limpio si existe, sino ejecuta pipeline."""
    if output_path.exists():
        mensaje_temporal("success", f"Usando dataset limpio existente: {output_path}")
        return pd.read_excel(output_path)

    mensaje_temporal("warning", "Dataset limpio no encontrado. Ejecutando pipeline...")

    salida = procesar_fn()

    mensaje_temporal("success", "Dataset generado correctamente.")

    return salida["df_limpio"]
