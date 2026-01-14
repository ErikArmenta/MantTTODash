# -*- coding: utf-8 -*-
"""
Created on Wed Jan 14 10:40:04 2026

@author: acer
"""

import streamlit as st
import pandas as pd
import altair as alt
import unicodedata
import base64  # Para la descarga del archivo
import json
from datetime import datetime

# 1. CONFIGURACIÓN DE PÁGINA
st.set_page_config(layout="wide", page_title="Maintenance Dashboard", page_icon="📊")

# 2. CARGA DE DATOS
SHEET_ID = '1RPQNG2Yrwb-3rhaOxOHPQvMxbObNYV72xCHQK_a4wzw'
URL = f'https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv'

@st.cache_data(ttl=60)
def load_data():
    try:
        import time
        cache_buster = f"&cache={int(time.time())}"
        df = pd.read_csv(URL + cache_buster)
        df.columns = df.columns.str.strip()
        df['Marca temporal'] = pd.to_datetime(df['Marca temporal'], errors='coerce')
        return df.dropna(subset=['Marca temporal'])
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return pd.DataFrame()

df_raw = load_data()

# --- FUNCIÓN MAESTRA DE LIMPIEZA ---
def super_limpieza(texto):
    if not texto or pd.isna(texto): return ""
    texto = ''.join(c for c in unicodedata.normalize('NFD', str(texto)) if unicodedata.category(c) != 'Mn')
    return "".join(filter(str.isalnum, texto)).upper()

# --- FUNCIÓN PARA GENERAR EL REPORTE HTML (INTERACTIVO REAL, CENTRADO Y DARK) ---
def get_html_report(df, depto, frec, charts):
    table_html = df.to_html(classes='mystyle', index=False)

    # Pre-procesamos las gráficas para forzar interactividad real
    def prep_chart(c):
        # 1. Forzamos que la gráfica sea interactiva antes de convertirla
        c = c.interactive()
        c_dict = c.to_dict()

        # 2. Ajustes manuales al JSON para asegurar respuesta en HTML
        c_dict['width'] = 'container'
        c_dict['height'] = 300  # Altura fija para evitar saltos

        # 3. Forzamos Tooltips si no venían activados
        if 'encoding' in c_dict:
            # Añadimos todos los campos al tooltip para que sea útil
            c_dict['encoding']['tooltip'] = [
                {"field": f, "type": "nominal" if df[f].dtype == 'object' else "quantitative"}
                for f in df.columns[:5] # Muestra las primeras 5 columnas en el tooltip
            ]

        return json.dumps(c_dict)

    c1_json = prep_chart(charts[0])
    c2_json = prep_chart(charts[1])
    c3_json = prep_chart(charts[2])
    c4_json = prep_chart(charts[3])

    html_content = f"""
    <html>
    <head>
        <script src="https://cdn.jsdelivr.net/npm/vega@5"></script>
        <script src="https://cdn.jsdelivr.net/npm/vega-lite@5"></script>
        <script src="https://cdn.jsdelivr.net/npm/vega-embed@6"></script>
        <style>
            body {{
                background-color: #0E1117;
                color: #FAFAFA;
                font-family: 'Segoe UI', sans-serif;
                padding: 40px;
                display: flex;
                flex-direction: column;
                align-items: center;
            }}
            .main-container {{ max-width: 1200px; width: 100%; }}
            h1, h2 {{ color: #FF4B4B; text-align: center; margin-bottom: 10px; }}
            .card {{
                background-color: #262730;
                padding: 20px;
                border-radius: 10px;
                margin-bottom: 20px;
                border: 1px solid #333;
                width: 100%;
                box-sizing: border-box;
            }}
            .grid {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
                margin-bottom: 20px;
                width: 100%;
            }}
            .chart-container {{
                background: #1e1e26;
                padding: 15px;
                border-radius: 8px;
                border: 1px solid #444;
                min-height: 400px;
                display: flex;
                flex-direction: column;
            }}
            .chart-box {{
                flex-grow: 1;
                width: 100%;
            }}
            .mystyle {{
                width: 100%;
                border-collapse: collapse;
                background-color: #262730;
                font-size: 0.8em;
            }}
            .mystyle th {{ background-color: #FF4B4B; color: white; padding: 12px; text-align: left; }}
            .mystyle td {{ padding: 10px; border-bottom: 1px solid #444; }}
            h3 {{ color: #FFA500; font-size: 1.1em; margin-bottom: 15px; text-align: center; border-bottom: 1px solid #333; padding-bottom: 5px; }}

            /* Vega Tooltip ESTILO STREAMLIT */
            #vg-tooltip-element {{
                background-color: #1e1e26 !important;
                color: white !important;
                border: 1px solid #FF4B4B !important;
                font-family: sans-serif !important;
                font-size: 12px !important;
            }}
        </style>
    </head>
    <body>
        <div class="main-container">
            <h1>📊 Maintenance Executive Report</h1>
            <div class="card">
                <h2>Department: {depto} | Frequency: {frec}</h2>
                <p style="text-align: center;"><strong>Engineer:</strong> Erik Armenta | <strong>Date:</strong> {pd.Timestamp.now().strftime('%d/%m/%Y')}</p>
            </div>

            <div class="grid">
                <div class="chart-container"><h3>Staff Activity</h3><div id="vis1" class="chart-box"></div></div>
                <div class="chart-container"><h3>Compliance Status</h3><div id="vis2" class="chart-box"></div></div>
                <div class="chart-container"><h3>History Timeline</h3><div id="vis3" class="chart-box"></div></div>
                <div class="chart-container"><h3>By Machine</h3><div id="vis4" class="chart-box"></div></div>
            </div>

            <div class="card" style="overflow-x: auto;">
                <h2>📋 Detailed Checklist Data</h2>
                {table_html}
            </div>
        </div>

        <script>
            const opt = {{
                "actions": false,
                "theme": "dark",
                "tooltip": true,
                "config": {{
                    "background": "transparent",
                    "view": {{ "stroke": "transparent" }},
                    "axis": {{ "gridColor": "#444" }}
                }}
            }};

            // Renderizado forzando interactividad
            vegaEmbed('#vis1', {c1_json}, opt).then(res => res.view.interactive(true));
            vegaEmbed('#vis2', {c2_json}, opt).then(res => res.view.interactive(true));
            vegaEmbed('#vis3', {c3_json}, opt).then(res => res.view.interactive(true));
            vegaEmbed('#vis4', {c4_json}, opt).then(res => res.view.interactive(true));
        </script>
    </body>
    </html>
    """
    b64 = base64.b64encode(html_content.encode()).decode()
    return f'<a href="data:text/html;base64,{b64}" download="Report_{depto}_{frec}.html" style="text-decoration:none;"><button style="width:100%; cursor:pointer; background-color:#FF4B4B; color:white; border:none; padding:10px; border-radius:5px; font-weight:bold;">📥 Download Full Executive Report</button></a>'

# --- 3. SIDEBAR ---
with st.sidebar:
    try:
        st.image("EA_2.png", width=200)
    except:
        st.title("🛠️ Maintenance Systems")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("🔄 Sync"):
            st.cache_data.clear()
            st.rerun()

    st.header("Control Filters")

    if not df_raw.empty:
        min_d = df_raw['Marca temporal'].min().date()
        max_d = df_raw['Marca temporal'].max().date()
        f_rango = st.date_input("Analysis Period", [min_d, max_d])

        depto = st.selectbox("Department", ["Producción", "Mantenimiento", "Soporte Eléctrico"])
        frecuencias = {
            "Producción": ["1S", "2S", "4M"],
            "Mantenimiento": ["2M", "4M", "1A"],
            "Soporte Eléctrico": ["6M"]
        }
        frec = st.selectbox("Frequency", frecuencias[depto])

        df_raw['ID de la maquina'] = df_raw['ID de la maquina'].astype(str).str.strip()
        maquina_opt = sorted(df_raw['ID de la maquina'].unique())
        maquina = st.multiselect("Machine ID", maquina_opt, default=maquina_opt)

    st.markdown("---")
    st.markdown("### 👨‍💻 Developer Info")
    st.info("**Developed by Master Engineer Erik Armenta**")
    st.caption("Maintenance Performance System v1.0")

# --- 4. LÓGICA DE FILTRADO ---
if not df_raw.empty:
    mask_base = (df_raw['Marca temporal'].dt.date >= f_rango[0]) & \
                (df_raw['Marca temporal'].dt.date <= f_rango[1]) & \
                (df_raw['ID de la maquina'].isin(maquina))

    df_f = df_raw.loc[mask_base].copy()
    df_f['Cat_Search'] = df_f['Categoría de mantenimiento'].apply(super_limpieza)

    val_depto = super_limpieza(depto[:4])
    val_frec = super_limpieza(frec)

    df_final = df_f[
        (df_f['Cat_Search'].str.contains(val_depto, na=False)) &
        (df_f['Cat_Search'].str.contains(val_frec, na=False))
    ].copy()

    # --- PREPARACIÓN DE GRÁFICAS PARA EL REPORTE ---
    if not df_final.empty:
        # Columna de Status para gráficas
        df_final['Status'] = df_final.apply(
            lambda x: 'Issue Found' if x.astype(str).str.contains('No cumple|No OK|No Cumple', case=False).any() else 'All OK', axis=1
        )

        c1 = alt.Chart(df_final).mark_bar().encode(
            x=alt.X('count()', title='Count'),
            y=alt.Y('Nombre del Técnico o Operador:N', sort='-x'),
            color=alt.value("#FF4B4B")
        ).properties(width=350, height=250)

        c2 = alt.Chart(df_final).mark_arc(innerRadius=50).encode(
            theta='count()',
            color=alt.Color('Status:N', scale=alt.Scale(domain=['All OK', 'Issue Found'], range=['#2ECC71', '#E74C3C']))
        ).properties(width=350, height=250)

        c3 = alt.Chart(df_final).mark_line(point=True, color='#FFA500').encode(
            x='Marca temporal:T', y='count()'
        ).properties(width=350, height=250)

        c4 = alt.Chart(df_final).mark_bar(color='#4CAF50').encode(
            x='ID de la maquina:N', y='count()'
        ).properties(width=350, height=250)

        # Botón de exportación en el Sidebar
        with st.sidebar:
            st.markdown("### 📥 Export Center")
            html_btn = get_html_report(
                df_final.dropna(axis=1, how='all').drop(columns=['Cat_Search', 'Status'], errors='ignore'),
                depto, frec, [c1, c2, c3, c4]
            )
            st.markdown(html_btn, unsafe_allow_html=True)

    # --- 5. CUERPO PRINCIPAL ---
    st.title(f"📊 Dashboard: {depto} {frec}")

    if df_final.empty:
        st.warning(f"No records found for {depto} {frec}.")
    else:
        tab1, tab2, tab3 = st.tabs(["📋 Checklist Details", "📈 Altair Analytics", "🗂️ Raw Data"])

        with tab1:
            st.subheader("Inspection Results")
            df_view = df_final.dropna(axis=1, how='all').drop(columns=['Cat_Search', 'Status'], errors='ignore')
            st.dataframe(df_view, use_container_width=True)

        with tab2:
            st.subheader("Performance Analysis")
            total = len(df_final)
            fallas = (df_final['Status'] == 'Issue Found').sum()

            m1, m2 = st.columns(2)
            m1.metric("Total Inspections", total)
            m2.metric("Critical Issues Found", fallas, delta=int(fallas), delta_color="inverse")

            st.divider()
            col1, col2 = st.columns(2)
            col3, col4 = st.columns(2)
            col1.altair_chart(c1, use_container_width=True)
            col2.altair_chart(c2, use_container_width=True)
            col3.altair_chart(c3, use_container_width=True)
            col4.altair_chart(c4, use_container_width=True)

        with tab3:
            st.subheader("Raw Data (Filtered)")
            st.write(df_f.drop(columns=['Cat_Search'], errors='ignore'))

