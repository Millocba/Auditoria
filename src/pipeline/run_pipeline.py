import pandas as pd
from pathlib import Path

from src.readers.read_excel import leer_dataset
from src.cleaners.clean_initial import analisis_inicial, limpieza_basica
from src.cleaners.clean_semantic import limpieza_semantica
from src.cleaners.normalize_fields import normalizar_dataset
from src.analytics.summary import generar_resumen_flotas, resumen_por_direccion_general


# === CONSTANTES ===
OUTPUT_PATH = Path("data/output")
OUTPUT_DATASET = OUTPUT_PATH / "flota_limpia.xlsx"
OUTPUT_RESUMEN_GENERAL = OUTPUT_PATH / "resumen_general.xlsx"
OUTPUT_RESUMEN_DG = OUTPUT_PATH / "resumen_por_dg.xlsx"


def procesar_dataset_y_guardar(ruta_excel_input: str = "data/input/dataset_vehiculos.xlsx"):
    """
    Ejecuta todo el pipeline de procesamiento:
    1. Leer dataset original
    2. Limpieza básica, semántica y normalización
    3. Guardar dataset limpio
    4. Generar resúmenes y guardarlos
    5. Retornar todos los outputs como dict

    Retorna:
        {
            "df_limpio": DataFrame,
            "resumen_general": DataFrame,
            "resumen_dg": DataFrame
        }
    """

    print("🔧 Procesando dataset para Streamlit...")

    # ======================
    # Preparar carpeta salida
    # ======================
    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

    # ======================
    # 1. Leer dataset
    # ======================
    ruta_input = Path(ruta_excel_input)

    if not ruta_input.exists():
        raise FileNotFoundError(f"❌ No se encontró el archivo de entrada: {ruta_input}")

    df = leer_dataset(ruta_input)

    if df is None or df.empty:
        raise ValueError("❌ El dataset leído está vacío. Verifique el archivo de entrada.")

    # ======================
    # 2. Ejecutar pipeline
    # ======================
    df = limpieza_basica(df)
    df = limpieza_semantica(df)
    df = normalizar_dataset(df)

    # ======================
    # 3. Guardar archivo limpio
    # ======================
    df.to_excel(OUTPUT_DATASET, index=False)
    print(f"📁 Dataset limpio guardado en: {OUTPUT_DATASET}")

    # ======================
    # 4. Generar resúmenes
    # ======================
    resumen_general = generar_resumen_flotas(df)
    resumen_dg = resumen_por_direccion_general(df)

    # Si las funciones devolviesen dicts:
    if isinstance(resumen_general, dict):
        resumen_general = pd.DataFrame([resumen_general])

    if isinstance(resumen_dg, dict):
        resumen_dg = pd.DataFrame(resumen_dg)

    # ======================
    # 5. Guardar resúmenes
    # ======================
    resumen_general.to_excel(OUTPUT_RESUMEN_GENERAL, index=False)
    resumen_dg.to_excel(OUTPUT_RESUMEN_DG, index=False)

    print("📊 Resúmenes generados y guardados.")

    # ======================
    # 6. Retornar todo (útil para Streamlit)
    # ======================
    return {
        "df_limpio": df,
        "resumen_general": resumen_general,
        "resumen_dg": resumen_dg,
    }
