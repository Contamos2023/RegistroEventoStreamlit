import streamlit as st
import pandas as pd
from datetime import datetime
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape
import io

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title="Registro Evento", layout="centered")

# --- FUNCIÓN GENERADORA DE STICKER (PDF) ---
def crear_sticker(nombre, cargo, empresa):
    buffer = io.BytesIO()
    # Definimos tamaño exacto: 7cm ancho x 5cm alto
    c = canvas.Canvas(buffer, pagesize=(7*cm, 5*cm))
    
    # Lógica de dibujo en el canvas (coordenadas X, Y)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(3.5*cm, 3.5*cm, nombre[:20]) # Cortar nombre si es muy largo
    
    c.setFont("Helvetica", 10)
    c.drawCentredString(3.5*cm, 2.5*cm, cargo[:25])
    
    c.setFont("Helvetica-Oblique", 10)
    c.drawCentredString(3.5*cm, 1.5*cm, empresa[:25])
    
    c.rect(0.1*cm, 0.1*cm, 6.8*cm, 4.8*cm) # Marco decorativo
    c.save()
    buffer.seek(0)
    return buffer

# --- GESTIÓN DE ESTADO (BASE DE DATOS EN MEMORIA) ---
if 'df_asistentes' not in st.session_state:
    # Estructura inicial vacía por si no suben archivo
    st.session_state.df_asistentes = pd.DataFrame(columns=[
        'Nombre', 'Apellido', 'Telefono', 'Email', 'Cargo', 'Empresa', 
        'Fecha_Registro', 'Hora_Registro', 'Estado'
    ])

st.title("📋 Check-in Evento Corporativo")
st.markdown("---")

# --- PASO 1: CARGAR BASE DE DATOS INICIAL ---
uploaded_file = st.file_uploader("Cargar Base de Datos Inicial (CSV o Excel)", type=['csv', 'xlsx'])

if uploaded_file is not None:
    if st.button("Procesar Archivo"):
        try:
            if uploaded_file.name.endswith('.csv'):
                df_nuevo = pd.read_csv(uploaded_file)
            else:
                df_nuevo = pd.read_excel(uploaded_file)
            
            # Estandarizar columnas (Asegúrate que el excel tenga estas cabeceras)
            # Agregamos columnas de control si no vienen
            if 'Estado' not in df_nuevo.columns:
                df_nuevo['Estado'] = 'Pendiente'
            if 'Fecha_Registro' not in df_nuevo.columns:
                df_nuevo['Fecha_Registro'] = ''
                
            st.session_state.df_asistentes = df_nuevo
            st.success(f"Base de datos cargada con {len(df_nuevo)} registros.")
        except Exception as e:
            st.error(f"Error al leer el archivo: {e}")

            # --- PASO 2: BUSCADOR DE ASISTENTE ---
st.header("🔍 Buscar Asistente")
busqueda = st.text_input("Ingrese Email o Nombre para buscar:")

usuario_encontrado = None

if busqueda:
    # Filtramos el DataFrame buscando coincidencias (case insensitive)
    mask = st.session_state.df_asistentes.astype(str).apply(
        lambda x: x.str.contains(busqueda, case=False, na=False)
    ).any(axis=1)
    
    resultados = st.session_state.df_asistentes[mask]
    
    if not resultados.empty:
        st.info("Usuario encontrado en la base de datos.")
        usuario_seleccionado = st.selectbox("Seleccione el asistente:", results_format_func=lambda x: f"{x['Nombre']} {x['Apellido']}")
        # Nota: En un caso real, haríamos esto con índices, simplificado para el ejemplo:
        idx = resultados.index[0] # Tomamos el primero que coincide
        
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Empresa:** {st.session_state.df_asistentes.at[idx, 'Empresa']}")
        with col2:
            st.write(f"**Cargo:** {st.session_state.df_asistentes.at[idx, 'Cargo']}")
            
        if st.button("✅ Confirmar Asistencia"):
            now = datetime.now()
            st.session_state.df_asistentes.at[idx, 'Fecha_Registro'] = now.strftime("%Y-%m-%d")
            st.session_state.df_asistentes.at[idx, 'Hora_Registro'] = now.strftime("%H:%M:%S")
            st.session_state.df_asistentes.at[idx, 'Estado'] = "Asiste"
            st.success(f"Asistencia registrada a las {now.strftime('%H:%M:%S')}")
            
            # Generar Sticker
            nombre_completo = f"{st.session_state.df_asistentes.at[idx, 'Nombre']} {st.session_state.df_asistentes.at[idx, 'Apellido']}"
            pdf_bytes = crear_sticker(nombre_completo, st.session_state.df_asistentes.at[idx, 'Cargo'], st.session_state.df_asistentes.at[idx, 'Empresa'])
            
            st.download_button(
                label="🖨️ Descargar Sticker",
                data=pdf_bytes,
                file_name=f"sticker_{nombre_completo}.pdf",
                mime="application/pdf"
            )

    else:
        st.warning("Usuario NO encontrado. Proceder a registro manual.")
        
        # --- PASO 3: REGISTRO MANUAL ---
        with st.form("registro_manual"):
            col1, col2 = st.columns(2)
            new_nombre = col1.text_input("Nombre")
            new_apellido = col2.text_input("Apellido")
            new_email = col1.text_input("Email")
            new_tel = col2.text_input("Teléfono")
            new_cargo = col1.text_input("Cargo")
            new_empresa = col2.text_input("Empresa")
            
            submitted = st.form_submit_button("Registrar Nuevo Asistente")
            
            if submitted:
                now = datetime.now()
                nuevo_registro = {
                    'Nombre': new_nombre,
                    'Apellido': new_apellido,
                    'Telefono': new_tel,
                    'Email': new_email,
                    'Cargo': new_cargo,
                    'Empresa': new_empresa,
                    'Fecha_Registro': now.strftime("%Y-%m-%d"),
                    'Hora_Registro': now.strftime("%H:%M:%S"),
                    'Estado': 'Registro Nuevo'
                }
                # Agregar al DataFrame usando concat
                st.session_state.df_asistentes = pd.concat([
                    st.session_state.df_asistentes, 
                    pd.DataFrame([nuevo_registro])
                ], ignore_index=True)
                
                st.success("¡Registro manual exitoso!")
                
                # Generar Sticker Manual
                nombre_completo = f"{new_nombre} {new_apellido}"
                pdf_bytes = crear_sticker(nombre_completo, new_cargo, new_empresa)
                
                st.download_button(
                    label="🖨️ Descargar Sticker",
                    data=pdf_bytes,
                    file_name=f"sticker_{nombre_completo}.pdf",
                    mime="application/pdf"
                )

# --- DESCARGA FINAL DE DATOS ---
st.markdown("---")
st.header("💾 Guardar Cambios")
if st.button("Descargar Base Actualizada"):
    # Convertir DF a CSV para descarga
    csv = st.session_state.df_asistentes.to_csv(index=False).encode('utf-8')
    st.download_button(
        "Descargar CSV Final",
        csv,
        "asistentes_final.csv",
        "text/csv",
        key='download-csv'
    )