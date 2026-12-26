import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# Configuración de página (Estética ejecutiva oscura tipo FinOps / Zunii)
st.set_page_config(
    page_title="Zunii GreenOps | Auditoría Energética",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS personalizados para igualar la estética de la Solemne II
st.markdown("""
<style>
    .stApp {
        background-color: #0B1120;
        color: #F8FAFC;
    }
    .header-box {
        background: linear-gradient(135deg, #111827 0%, #1E293B 100%);
        border: 1px solid #F59E0B;
        border-radius: 12px;
        padding: 20px 26px;
        margin-bottom: 22px;
    }
    .badge {
        background-color: rgba(245, 158, 11, 0.15);
        color: #FBBF24;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.5px;
    }
    .kpi-card {
        background-color: #111827;
        border: 1px solid #1F2937;
        border-radius: 10px;
        padding: 18px;
        text-align: left;
    }
    .kpi-title {
        color: #94A3B8;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 26px;
        font-weight: 800;
        margin-bottom: 4px;
    }
    .kpi-sub {
        color: #64748B;
        font-size: 12px;
    }
</style>
""", unsafe_allow_html=True)

# Mapa de operaciones por escenario para calcular Green Unit Economics
OPERACIONES_POR_ESCENARIO = {
    "Operacion_Diaria_Base": 182,     # 165 visitas + 17 ventas
    "Cierre_Mensual_Base": 5500,      # 5.000 MAU + 500 ventas
    "Drop_Y2K_Sin_Optimizar": 50000,  # Pico 10x (50.000 consultas)
    "Drop_Y2K_Optimizado": 50000      # Pico 10x (50.000 consultas)
}


@st.cache_data
def cargar_datos(ruta_csv="emissions.csv"):
    if not os.path.exists(ruta_csv):
        return None
    df = pd.read_csv(ruta_csv)

    # Normalización segura de columnas para evitar errores entre versiones de CodeCarbon
    if "project_name" not in df.columns:
        df["project_name"] = [f"Ejecucion_{i+1}" for i in range(len(df))]

    # Si hubo re-ejecuciones previas, conservar la última medición de cada escenario
    df = df.drop_duplicates(subset=["project_name"], keep="last").reset_index(drop=True)

    df["duration"] = pd.to_numeric(df.get("duration", 0.0), errors="coerce").fillna(0.0)
    df["energy_consumed"] = pd.to_numeric(df.get("energy_consumed", 0.0), errors="coerce").fillna(0.0)
    df["emissions"] = pd.to_numeric(df.get("emissions", 0.0), errors="coerce").fillna(0.0)

    # Conversiones físicas exactas
    df["energia_wh"] = df["energy_consumed"] * 1000.0
    df["energia_joules"] = df["energia_wh"] * 3600.0
    df["emisiones_gco2"] = df["emissions"] * 1000.0

    # Métricas de hardware (con respaldo seguro si la columna no existe)
    if "cpu_utilization_percent" in df.columns:
        df["cpu_pct"] = pd.to_numeric(df["cpu_utilization_percent"], errors="coerce").fillna(0.0)
    elif "cpu_energy" in df.columns:
        df["cpu_pct"] = (pd.to_numeric(df["cpu_energy"], errors="coerce").fillna(0.0) * 10000).clip(0, 100)
    else:
        df["cpu_pct"] = 0.0

    if "ram_used_gb" in df.columns:
        df["ram_gb"] = pd.to_numeric(df["ram_used_gb"], errors="coerce").fillna(0.0)
    elif "ram_energy" in df.columns:
        df["ram_gb"] = pd.to_numeric(df["ram_energy"], errors="coerce").fillna(0.0)
    else:
        df["ram_gb"] = 0.0

    # Green Unit Economics
    df["operaciones"] = df["project_name"].map(OPERACIONES_POR_ESCENARIO).fillna(1000)
    df["mg_co2_por_op"] = (df["emisiones_gco2"] * 1000.0) / df["operaciones"]
    df["joules_por_op"] = df["energia_joules"] / df["operaciones"]

    return df


# --- CABECERA PRINCIPAL ---
st.markdown("""
<div class="header-box">
    <span class="badge">ZUNII Y2K DENIM — GREENOPS ENGINE v1.0</span>
    <h1 style="margin: 10px 0 4px 0; font-size: 32px;">
        Auditoría de <span style="color:#F59E0B;">Consumo Energético</span> & <span style="color:#38BDF8;">Huella de Carbono</span>
    </h1>
    <p style="color:#94A3B8; margin:0; font-size:15px;">
        Telemetría ambiental con CodeCarbon para la plataforma E-Commerce Link-in-Bio & Backoffice Autónomo de Zunii.
    </p>
</div>
""", unsafe_allow_html=True)

df_raw = cargar_datos()

if df_raw is None or df_raw.empty:
    st.error("No se encontró el archivo 'emissions.csv'. Ejecuta primero 'python medicion_zunii.py' en tu terminal.")
    st.stop()

# --- SIDEBAR INTERACTIVO ---
st.sidebar.markdown("### Parámetros de Visualización")
escenarios_disponibles = df_raw["project_name"].tolist()
seleccion = st.sidebar.multiselect(
    "Ejecuciones a comparar:",
    options=escenarios_disponibles,
    default=escenarios_disponibles
)

unidad_energia = st.sidebar.radio(
    "Unidad de Energía:",
    options=["Joules (J)", "Watt-hora (Wh)"],
    index=0,
    help="Conversión física: 1 Wh = 3.600 Joules"
)

if not seleccion:
    st.warning("Selecciona al menos una ejecución en el panel lateral para visualizar las métricas.")
    st.stop()

df = df_raw[df_raw["project_name"].isin(seleccion)].copy()

# --- CÁLCULO DE KPIS SUPERIORES ---
es_joules = unidad_energia.startswith("Joules")
col_energia = "energia_joules" if es_joules else "energia_wh"
etiqueta_unidad = "J" if es_joules else "Wh"
formato_energia = "{:,.2f}" if es_joules else "{:.6f}"

energia_total = df[col_energia].sum()
emisiones_totales = df["emisiones_gco2"].sum()
tiempo_total = df["duration"].sum()

# Cálculo de ahorro energético en Stress Test (Sin Optimizar vs Optimizado)
ahorro_pct = 0.0
sin_opt = df_raw[df_raw["project_name"] == "Drop_Y2K_Sin_Optimizar"]
con_opt = df_raw[df_raw["project_name"] == "Drop_Y2K_Optimizado"]
if not sin_opt.empty and not con_opt.empty:
    e_sin = sin_opt["energia_joules"].values[0]
    e_con = con_opt["energia_joules"].values[0]
    if e_sin > 0:
        ahorro_pct = ((e_sin - e_con) / e_sin) * 100.0

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">Consumo Energético Total</div>
        <div class="kpi-value" style="color:#F8FAFC;">{formato_energia.format(energia_total)} {etiqueta_unidad}</div>
        <div class="kpi-sub">Suma de ejecuciones filtradas</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">Emisiones Totales (CO2eq)</div>
        <div class="kpi-value" style="color:#F59E0B;">{emisiones_totales:.6f} g</div>
        <div class="kpi-sub">Equivalente gCO2eq generado</div>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">Tiempo Total de Cómputo</div>
        <div class="kpi-value" style="color:#38BDF8;">{tiempo_total:.3f} s</div>
        <div class="kpi-sub">Duración acumulada de procesos</div>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">Ahorro Optimización Pico 10x</div>
        <div class="kpi-value" style="color:#10B981;">{ahorro_pct:.1f}%</div>
        <div class="kpi-sub">Reducción O(n) vs Caché O(1)</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# --- GRÁFICOS INTERACTIVOS (PLOTLY) ---
col_graf1, col_graf2 = st.columns(2)

paleta_barras = ["#38BDF8", "#818CF8", "#F59E0B", "#10B981"]

with col_graf1:
    fig_energia = px.bar(
        df,
        x="project_name",
        y=col_energia,
        color="project_name",
        text_auto=".4f" if not es_joules else ".2f",
        color_discrete_sequence=paleta_barras,
        title=f"Consumo Energético por Ejecución ({unidad_energia})",
        labels={"project_name": "Escenario", col_energia: f"Energía ({etiqueta_unidad})"}
    )
    fig_energia.update_layout(
        plot_bgcolor="#111827",
        paper_bgcolor="#111827",
        font_color="#F8FAFC",
        showlegend=False,
        margin=dict(t=50, b=30, l=20, r=20)
    )
    st.plotly_chart(fig_energia, use_container_width=True)

with col_graf2:
    fig_co2 = px.bar(
        df,
        x="project_name",
        y="emisiones_gco2",
        color="project_name",
        text_auto=".6f",
        color_discrete_sequence=paleta_barras,
        title="Emisiones de Carbono Equivalentes (gCO2eq)",
        labels={"project_name": "Escenario", "emisiones_gco2": "Emisiones (gCO2eq)"}
    )
    fig_co2.update_layout(
        plot_bgcolor="#111827",
        paper_bgcolor="#111827",
        font_color="#F8FAFC",
        showlegend=False,
        margin=dict(t=50, b=30, l=20, r=20)
    )
    st.plotly_chart(fig_co2, use_container_width=True)

# Gráfico 3: Uso de Hardware (CPU % y RAM GB)
fig_hw = make_subplots(specs=[[{"secondary_y": True}]])
fig_hw.add_trace(
    go.Bar(
        x=df["project_name"],
        y=df["cpu_pct"],
        name="Uso CPU (%)",
        marker_color="#38BDF8"
    ),
    secondary_y=False
)
fig_hw.add_trace(
    go.Scatter(
        x=df["project_name"],
        y=df["ram_gb"],
        name="Memoria RAM (GB)",
        mode="lines+markers+text",
        text=[f"{v:.3f} GB" for v in df["ram_gb"]],
        textposition="top center",
        marker=dict(size=10, color="#F59E0B"),
        line=dict(width=3, color="#F59E0B")
    ),
    secondary_y=True
)
fig_hw.update_layout(
    title="Utilización de Recursos de Hardware (CPU % y RAM GB)",
    plot_bgcolor="#111827",
    paper_bgcolor="#111827",
    font_color="#F8FAFC",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(t=60, b=30, l=20, r=20)
)
fig_hw.update_yaxes(title_text="CPU (%)", secondary_y=False, gridcolor="#1F2937")
fig_hw.update_yaxes(title_text="RAM (GB)", secondary_y=True, showgrid=False)
st.plotly_chart(fig_hw, use_container_width=True)

# --- TABLA DE GREEN UNIT ECONOMICS ---
st.markdown("### Green Unit Economics & Resultados Consolidados")
tabla_mostrar = df[[
    "project_name", "operaciones", "duration", "energia_wh",
    "energia_joules", "emisiones_gco2", "mg_co2_por_op", "joules_por_op"
]].copy()

tabla_mostrar.columns = [
    "Escenario", "Consultas / Ventas", "Tiempo (s)", "Energía (Wh)",
    "Energía (Joules)", "Emisiones (gCO2eq)", "mgCO2eq / Operación", "Joules / Operación"
]

st.dataframe(
    tabla_mostrar.style.format({
        "Consultas / Ventas": "{:,}",
        "Tiempo (s)": "{:.4f}",
        "Energía (Wh)": "{:.6f}",
        "Energía (Joules)": "{:.2f}",
        "Emisiones (gCO2eq)": "{:.6f}",
        "mgCO2eq / Operación": "{:.4f}",
        "Joules / Operación": "{:.4f}"
    }),
    use_container_width=True,
    hide_index=True
)