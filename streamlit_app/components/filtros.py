import streamlit as st

def aplicar_filtros_sidebar(df):
    st.sidebar.header("Filtros")

    df_filtrado = df.copy()

    # -----------------------------
    # FILTRO: Dirección General
    # -----------------------------
    lista_dg = sorted(df["DireccionGral"].dropna().unique())

    dg = st.sidebar.multiselect(
        "Dirección General",
        lista_dg,
    )

    if dg:
        df_filtrado = df_filtrado[df_filtrado["DireccionGral"].isin(dg)]

    # -----------------------------
    # FILTRO: Dependencia (DINÁMICO)
    # -----------------------------
    # Dependencias disponibles según DG
    if dg:
        dependencias_disponibles = (
            df[df["DireccionGral"].isin(dg)]["Dependencia"]
            .dropna()
            .unique()
        )
    else:
        dependencias_disponibles = df["Dependencia"].dropna().unique()

    dep = st.sidebar.multiselect(
        "Dependencia",
        sorted(dependencias_disponibles),
    )

    if dep:
        df_filtrado = df_filtrado[df_filtrado["Dependencia"].isin(dep)]

    # -----------------------------
    # FILTRO: Estado (con valor por defecto)
    # -----------------------------
    estados = sorted(df["Estado"].dropna().unique())

    # Si "EN SERVICIO" existe → seleccionarlo automáticamente
    estado_default = ["EN SERVICIO"] if "EN SERVICIO" in estados else []

    est = st.sidebar.multiselect(
        "Estado",
        estados,
        default=estado_default
    )

    if est:
        df_filtrado = df_filtrado[df_filtrado["Estado"].isin(est)]

    # -----------------------------
    # FILTRO: Marca
    # -----------------------------
    marca = st.sidebar.multiselect(
        "Marca",
        sorted(df["Marca"].dropna().unique())
    )
    if marca:
        df_filtrado = df_filtrado[df_filtrado["Marca"].isin(marca)]

    return df_filtrado

