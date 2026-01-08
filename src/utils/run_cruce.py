from pathlib import Path
from cruce_telemetria import (
    Config,
    leer_flota, leer_telemetria,
    clasificar_alias,
    construir_dispositivos_por_matricula, construir_dispositivos_por_motor,
    enriquecer_flota,
    investigar_sd_y_alias_motor,
    resumen_numerico,
    to_excel_safe
)

def main():
    DIR_IN = Path(r"D:\Auditoria\proyecto_indicadores\data\input\telemetria")
    DIR_OUT = Path(r"D:\Auditoria\proyecto_indicadores\data\output\telemetria")
    DIR_OUT.mkdir(parents=True, exist_ok=True)

    # Ajustá SOLO si tu columna motor se llama distinto
    cfg = Config(col_motor_flota="NumeroMotor", motor_last_n=7)

    flota_path = DIR_IN / "flota060126.xlsx"
    tel_path   = DIR_IN / "telemetria_enero060126.xlsx"

    df_flota = leer_flota(flota_path, cfg)
    df_tel = leer_telemetria(tel_path, cfg)

    # Clasificar alias (matrícula vs motor vs desconocido)
    df_tel = clasificar_alias(df_tel, df_flota, cfg)

    # Tablas de dispositivos (resumen por móvil/motor)
    disp_mat = construir_dispositivos_por_matricula(df_tel, cfg)
    disp_motor = construir_dispositivos_por_motor(df_tel, cfg)

    # Flota enriquecida
    df_maestro = enriquecer_flota(df_flota, disp_mat, disp_motor, cfg)

    # Investigación específica S/D + alias motor
    audits = investigar_sd_y_alias_motor(df_maestro, df_tel, cfg)

    # Resumen numérico para validación
    resumen = resumen_numerico(df_flota, df_tel, disp_mat, disp_motor)
    print(resumen)

    out_xlsx = DIR_OUT / "flota_enriquecida_telemetria_auditoria.xlsx"

    def _write(writer):
        # hoja resumen (como df para que quede en el excel)
        (  # pequeño df de resumen
            __import__("pandas").DataFrame([resumen])
        ).to_excel(writer, sheet_name="RESUMEN", index=False)

        df_maestro.to_excel(writer, sheet_name="FLOTA_ENRIQUECIDA", index=False)

        # auditorías
        audits["flota_sd"].to_excel(writer, sheet_name="FLOTA_SD", index=False)
        audits["tel_alias_motor"].to_excel(writer, sheet_name="TEL_ALIAS_MOTOR", index=False)
        audits["cruces_sd_motor"].to_excel(writer, sheet_name="CRUCE_SD_MOTOR", index=False)
        audits["tel_num_desconocido"].to_excel(writer, sheet_name="TEL_NUM_DESCONOCIDO", index=False)

        # controles útiles
        df_maestro[df_maestro["alerta_2_dispositivos"] == True].to_excel(writer, sheet_name="2+_DISPOSITIVOS", index=False)
        df_maestro[df_maestro["tiene_telemetria"] == False].to_excel(writer, sheet_name="FLOTA_SIN_TEL", index=False)

        # duplicados potenciales en flota por matrícula o motor_lastN (para auditoría)
        dup_mat = df_maestro[df_maestro["matricula_num"].duplicated(keep=False)].sort_values("matricula_num")
        dup_mat.to_excel(writer, sheet_name="DUP_MATRICULA_FLOTA", index=False)

        dup_motor = df_maestro[(df_maestro["motor_lastN"] != "") & df_maestro["motor_lastN"].duplicated(keep=False)].sort_values("motor_lastN")
        dup_motor.to_excel(writer, sheet_name="DUP_MOTORLASTN_FLOTA", index=False)

    saved = to_excel_safe(out_xlsx, _write)
    print("✅ Excel generado:", saved)

if __name__ == "__main__":
    main()
