import pandas as pd
from pathlib import Path

# Estructura esperada del archivo Excel
EXPECT_COLUMNS = [
    'Matricula', 'Dominio', 'Dependencia', 'Identificable', 'TipoVehiculo',
    'Marca', 'Modelo', 'Color', 'NumeroChasis', 'NumeroMotor', 'Año',
    'Procedencia', 'TipoCombustible', 'CapacidadTanque', 'RelacionConsumo',
    'ExcepcionOdometro', 'FechaHastaExcepcionOdometro', 'NumeroTarjeta',
    'NumeroContrato', 'LimiteSaldo', 'LimiteLitros', 'RetiraDni',
    'RetiraNombre', 'Cupo', 'Estado', 'SubEstado', 'DireccionGral'
]

def leer_dataset(path_excel: str):
    """
    Lee el archivo Excel original, valida columnas y devuelve un DataFrame.
    También copia el archivo a data/raw/ para mantener trazabilidad.
    """

    path_excel = Path(path_excel)
    if not path_excel.exists():
        raise FileNotFoundError(f"El archivo no existe: {path_excel}")

    # Guardar copia en data/raw/
    raw_path = Path("data/raw") / path_excel.name
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_bytes(path_excel.read_bytes())

    # Cargar el Excel
    df = pd.read_excel(path_excel, engine='openpyxl')

    # Validar columnas
    if list(df.columns) != EXPECT_COLUMNS:
        raise ValueError(
            "Las columnas no coinciden con la estructura esperada."
            f"Esperado: {EXPECT_COLUMNS}"
            f"Recibido: {list(df.columns)}"
        )

    return df