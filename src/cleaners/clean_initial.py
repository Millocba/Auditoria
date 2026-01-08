import pandas as pd


def analisis_inicial(df: pd.DataFrame):
    """
    Realiza un análisis estructural del dataset ORIGINAL.
    Esta función NO modifica el dataset. Solo diagnostica problemas.
    Es el primer paso obligatorio antes de la limpieza real.

    Retorna un diccionario con:
    - filas
    - columnas
    - nulos por columna
    - tipos de datos
    - duplicados
    - valores únicos (muestras)
    """

    diagnostico = {}

    diagnostico["cantidad_filas"] = len(df)
    diagnostico["cantidad_columnas"] = len(df.columns)
    diagnostico["tipos_datos"] = df.dtypes.apply(lambda t: str(t)).to_dict()
    diagnostico["nulos_por_columna"] = df.isnull().sum().to_dict()
    diagnostico["duplicados"] = df.duplicated().sum()

    # Para texto: ver muestras sin inundar la consola
    muestras_unicas = {}
    for col in df.columns:
        if df[col].dtype == "object":
            muestras_unicas[col] = df[col].dropna().unique()[:5].tolist()
        else:
            muestras_unicas[col] = "—"
    diagnostico["muestras_valores_unicos"] = muestras_unicas

    return diagnostico


def limpieza_basica(df: pd.DataFrame) -> pd.DataFrame:
    """
    Segunda fase: limpiar estructuralmente el dataset.
    - Eliminar filas vacías
    - Quitar columnas vacías
    - Normalizar espacios en strings
    - Reemplazos iniciales de valores inválidos
    """

    df = df.copy()

    # 1. Eliminar FILAS completamente vacías
    df.dropna(how='all', inplace=True)

    # 2. Eliminar COLUMNAS completamente vacías
    df.dropna(axis=1, how='all', inplace=True)

    # 3. Normalizar texto: quitar espacios, saltos, etc.
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].astype(str).str.strip().str.replace(r'\s+', ' ', regex=True)

    # 4. Reemplazar textos típicos de "sin dato"
    reemplazos = ["-", "--", "N/D", "n/d", "N/A", "n/a", "None", "null", ""]
    df.replace(reemplazos, pd.NA, inplace=True)

    # 5. Quitar duplicados iniciales
    df.drop_duplicates(inplace=True)

    return df
