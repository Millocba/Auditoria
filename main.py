from src.readers.read_excel import leer_dataset
from src.cleaners.clean_initial import analisis_inicial, limpieza_basica
from src.cleaners.clean_semantic import limpieza_semantica
from src.cleaners.normalize_fields import normalizar_dataset
from src.analytics.summary import generar_resumen_flotas, resumen_por_direccion_general


def main():
    print("🚀 Proyecto iniciado correctamente.\n")

    ruta = 'data/input/dataset_vehiculos.xlsx'

    # 1. Leer dataset
    df_raw = leer_dataset(ruta)

    # 2. -------------------------------------
    # ANÁLISIS DIAGNÓSTICO INICIAL
    # -------------------------------------
    diag = analisis_inicial(df_raw)

    print("\n📌 DIAGNÓSTICO DE DATOS:")
    for k, v in diag.items():
        print(f"\n== {k.upper()} ==\n{v}")

    # 3. Limpieza básica
    df_clean = limpieza_basica(df_raw)

    # 4. limpieza semántica
    df_final = limpieza_semantica(df_clean)

    # 5. normalización de campos
    df_normalized = normalizar_dataset(df_final)

    # diagnóstico final
    diag_final = analisis_inicial(df_normalized)
    print("\n📌 DIAGNÓSTICO FINAL DE DATOS:")
    for k, v in diag_final.items():
        print(f"\n== {k.upper()} ==\n{v}")
    print("\n✅ Proceso completado exitosamente.")

    # 6. Resumen general
    resumen = generar_resumen_flotas(df_normalized)
    print("\n📊 RESUMEN GENERAL:")
    print(resumen)

    # 7. Resumen por Dirección General
    resumen_dg = resumen_por_direccion_general(df_normalized)
    print("\n📊 RESUMEN POR DIRECCIÓN GENERAL:")
    print(resumen_dg)

if __name__ == '__main__':
    main()