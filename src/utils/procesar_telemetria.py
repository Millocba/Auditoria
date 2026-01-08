import pandas as pd
import os
import locale

# ============================
# CONFIGURACIÓN
# ============================
DIR_INPUT = r"D:\Auditoria\proyecto_indicadores\data\input\telemetria"
DIR_OUT   = r"D:\Auditoria\proyecto_indicadores\data\output\telemetria"

# Intenta poner el locale en español (probar estas variantes en Windows)
for loc in ['es_AR.utf8', 'es_ES.utf8', 'Spanish_Argentina.1252', 'Spanish_Spain.1252']:
    try:
        locale.setlocale(locale.LC_TIME, loc)
        print(f"✅ Locale de tiempo configurado en: {loc}")
        break
    except locale.Error:
        continue


"""
Función para limpiar y procesar datos de telemetría.
consiste en leer archivo xlsx, ordenar por fechas, para separar los datos que no reportan 
actividad en el mes en curso.
"""

def procesar_telemetria(file_path: str) -> pd.DataFrame:
    # Leer el archivo xlsx como DataFrame
    df = pd.read_excel(file_path, engine='openpyxl')

    # Nombre original de la columna en tu archivo
    col_fecha_raw = 'Hora de última transmisión'

    # 1) Asegurarnos de que esa columna es texto
    df[col_fecha_raw] = df[col_fecha_raw].astype(str).str.strip()

    # 2) Convertir a datetime con formato en español
    # Ejemplo esperado: "miércoles, 26 de noviembre de 2025 12:56:19"
    df['Fecha'] = pd.to_datetime(
        df[col_fecha_raw],
        format='%A, %d de %B de %Y %H:%M:%S',
        errors='coerce'
    )

    # 3) Ordenar por fecha Ascendente
    df = df.sort_values(by='Fecha', ascending=True).reset_index(drop=True)

    # 4) Eliminar filas sin fecha válida
    df = df.dropna(subset=['Fecha'])

    # 5) Obtener la fecha más reciente
    fecha_mas_reciente = df['Fecha'].max()

    # 6) Filtrar equipos que NO reportan en el mes en curso
    #    (mismo año y mismo mes que la fecha más reciente)
    df_filtrado = df[
        ~(
            (df['Fecha'].dt.year == fecha_mas_reciente.year) &
            (df['Fecha'].dt.month == fecha_mas_reciente.month)
        )
    ].copy()

    # 7) Leo archivo excel de flota flota28_11_25.xlsx para obtener lista de equipos
    archivo_flota = os.path.join(DIR_INPUT, "flota28_11_25.xlsx")
    df_flota = pd.read_excel(archivo_flota, engine='openpyxl')

    # Limpio espacios de Dominio en flota
    df_flota['Dominio'] = df_flota['Dominio'].astype(str).str.strip()

    # Limpio espacios de Placa en telemetría filtrada
    df_filtrado['Placa'] = df_filtrado['Placa'].astype(str).str.strip()

    # --- Cruce manual (bucle) ---
    estados = []
    matriculas = []

    for placa in df_filtrado['Placa']:
        fila = df_flota[df_flota['Dominio'] == placa]
        if not fila.empty:
            estados.append(fila.iloc[0]['Estado'])
            matriculas.append(fila.iloc[0]['Matricula'])
        else:
            estados.append('Desconocido')
            matriculas.append('Desconocida')

    # AGREGAR columnas al DataFrame
    df_filtrado['Estado'] = estados
    df_filtrado['Matricula'] = matriculas

    # limpio espacios de Alias en telemetría filtrada
    df_filtrado['Alias'] = df_filtrado['Alias'].astype(str).str.strip()

    # Si tiene estado desconocido, intento match por alias = matricula
    for idx, row in df_filtrado.iterrows():
        if row['Estado'] == 'Desconocido':
            alias = row['Alias']
            fila = df_flota[df_flota['Matricula'] == alias]
            if not fila.empty:
                df_filtrado.at[idx, 'Estado'] = fila.iloc[0]['Estado']
                df_filtrado.at[idx, 'Matricula'] = fila.iloc[0]['Matricula']

    # Ahora sí devolver completo
    return df_filtrado



if __name__ == "__main__":
    os.makedirs(DIR_OUT, exist_ok=True)

    archivo_telemetria = os.path.join(DIR_INPUT, "ReporteTelemetria26_25.xlsx")
    df_procesado = procesar_telemetria(archivo_telemetria)

    archivo_salida = os.path.join(DIR_OUT, "telemetria_procesada.csv")
    df_procesado.to_csv(archivo_salida, index=False, encoding='latin1', sep=';')
    print(f"✅ Archivo generado: {archivo_salida}")
