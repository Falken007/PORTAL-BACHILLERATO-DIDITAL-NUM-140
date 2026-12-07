import io
import os
import zipfile
from PIL import Image, ImageDraw, ImageFont
import pandas as pd
import streamlit as st

# Configuración de la página
st.set_page_config(
    page_title="Portal Escolar - Bachillerato Num. 140", page_icon="🎓"
)

st.title("Portal Escolar Digital")
st.markdown(
    "### Bachillerato Digital Núm. 140 (Santa Cruz Alpuyeca)"
)  #[span_1](start_span)[span_1](end_span)


# 1. Cargar bases de datos
@st.cache_data
def leer_csv_seguro():
  df_alumnos = (
      pd.read_csv("alumnos.csv", dtype={"NIA": str})
      if os.path.exists("alumnos.csv")
      else None
  )
  df_calif = (
      pd.read_csv("calificaciones.csv", dtype={"NIA": str})
      if os.path.exists("calificaciones.csv")
      else None
  )
  return df_alumnos, df_calif


df_alumnos, df_calif = cargar_datos()

if df_alumnos is not None:
  # Menú de navegación en la barra lateral
  st.sidebar.header("Menú de Navegación")
  modo = st.sidebar.radio(
      "Selecciona el modo:", ["Acceso Alumnos", "Panel Administrativo (ZIP)"]
  )

  # --- MODO 1: ACCESO DE ALUMNOS ---
  if modo == "Acceso Alumnos":
    st.sidebar.subheader("Consulta de Alumno")
    nia_ingresado = st.sidebar.text_input("Ingresa tu número de NIA")

    if nia_ingresado:
      alumno = df_alumnos[df_alumnos["NIA"] == nia_ingresado.strip()]

      if not alumno.empty:
        nombre = alumno.iloc[0]["Nombre"]
        grado = alumno.iloc[0]["Grado"]
        curp = alumno.iloc[0]["CURP"]
        nia = alumno.iloc[0]["NIA"]
        foto_filename = alumno.iloc[0]["Foto"]

        st.sidebar.success(f"¡Bienvenido/a, {nombre}!")

        # Pestañas para elegir entre Credencial y Boleta
        tab1, tab2 = st.tabs(
            ["🆔 Mi Credencial Digital", "📊 Mi Boleta de Calificaciones"]
        )

        # --- PESTAÑA 1: CREDENCIAL ---
        with tab1:
          st.subheader("Tu Credencial Digital")
          col1, col2 = st.columns([1, 1])
          with col1:
            st.write(f"**Nombre:** {nombre}")
            st.write(f"**Grado:** {grado}")
            st.write(f"**CURP:** {curp}")
            st.write(f"**NIA:** {nia}")

          plantilla_path = "plantilla_credencial.jpg"
          if os.path.exists(plantilla_path):
            base_img = Image.open(plantilla_path).convert("RGB")
            draw = ImageDraw.Draw(base_img)

            try:
              font_nombre = ImageFont.truetype("arial.ttf", 40)
              font_datos = ImageFont.truetype("arial.ttf", 35)
              font_grado = ImageFont.truetype("arial.ttf", 70)
            except:
              font_nombre = ImageFont.load_default()
              font_datos = ImageFont.load_default()
              font_grado = ImageFont.load_default()

            pos_grado = (150, 100)
            pos_nombre = (350, 650)
            pos_curp = (300, 1350)
            pos_nia = (300, 1480)
            pos_foto = (380, 780)

            draw.text(pos_grado, str(grado), fill="white", font=font_grado)
            draw.text(
                pos_nombre,
                str(nombre),
                fill="black",
                font=font_nombre,
                anchor="mm",
            )
            draw.text(pos_curp, str(curp), fill="black", font=font_datos)
            draw.text(pos_nia, str(nia), fill="black", font=font_datos)

            ruta_foto = os.path.join("fotos", str(foto_filename))
            if os.path.exists(ruta_foto):
              foto_alumno = Image.open(ruta_foto).convert("RGB")
              foto_alumno = foto_alumno.resize((350, 350))
              base_img.paste(foto_alumno, pos_foto)

            st.image(
                base_img,
                caption="Credencial Oficial Generada",
                use_column_width=True,
            )

            output_path = f"credencial_{nia}.jpg"
            base_img.save(output_path)

            with open(output_path, "rb") as file:
              st.download_button(
                  label="📥 Descargar mi credencial",
                  data=file,
                  file_name=f"credencial_{nia}.jpg",
                  mime="image/jpeg",
              )
          else:
            st.error("Falta el archivo 'plantilla_credencial.jpg'.")

        # --- PESTAÑA 2: BOLETA DE CALIFICACIONES ---
        with tab2:
          st.subheader("Boleta de Calificaciones")
          st.write(f"**Alumno:** {nombre} | **Grado:** {grado}")

          if df_calif is not None:
            # Filtrar calificaciones del alumno por NIA
            calif_alumno = df_calif[df_calif["NIA"] == nia_ingresado.strip()]

            if not calif_alumno.empty:
              # Mostrar tabla limpia sin la columna NIA
              tabla_mostrar = calif_alumno.drop(columns=["NIA"])
              st.dataframe(tabla_mostrar, use_container_width=True)

              # Opción de descarga de boleta en CSV
              csv_boleta = tabla_mostrar.to_csv(index=False).encode("utf-8")
              st.download_button(
                  label="📥 Descargar boleta en formato CSV",
                  data=csv_boleta,
                  file_name=f"boleta_{nia}.csv",
                  mime="text/csv",
              )
            else:
              st.info(
                  "Aún no hay calificaciones registradas para este número de"
                  " NIA."
              )
          else:
            st.warning(
                "No se encontró el archivo de calificaciones"
                " ('calificaciones.csv')."
            )

      else:
        st.sidebar.error("NIA no encontrado. Verifica tus datos.")
    else:
      st.info("Ingresa tu NIA en la barra lateral para consultar tus datos.")

  # --- MODO 2: PANEL ADMINISTRATIVO (CON CONTRASEÑA) ---
  elif modo == "Panel Administrativo (ZIP)":
    st.subheader("Panel Administrativo - Generación Masiva")
    password_ingresada = st.sidebar.text_input(
        "Contraseña de Administrador", type="password"
    )

    if password_ingresada == "BD140Alpuyeca":
      st.sidebar.success("¡Acceso de administrador concedido!")
      st.markdown(
          "Haz clic para empaquetar todas las credenciales de los alumnos en"
          " un archivo ZIP."
      )

      if st.button("🚀 Generar todas las credenciales en ZIP"):
        plantilla_path = "plantilla_credencial.jpg"

        if not os.path.exists(plantilla_path):
          st.error("Falta el archivo 'plantilla_credencial.jpg'.")
        else:
          zip_buffer = io.BytesIO()

          with zipfile.ZipFile(
              zip_buffer, "w", zipfile.ZIP_DEFLATED
          ) as zip_file:
            barra_progresso = st.progress(0)
            total_alumnos = len(df_alumnos)

            for index, row in df_alumnos.iterrows():
              nombre = row["Nombre"]
              grado = row["Grado"]
              curp = row["CURP"]
              nia = row["NIA"]
              foto_filename = row["Foto"]

              base_img = Image.open(plantilla_path).convert("RGB")
              draw = ImageDraw.Draw(base_img)

              try:
                font_nombre = ImageFont.truetype("arial.ttf", 40)
                font_datos = ImageFont.truetype("arial.ttf", 35)
                font_grado = ImageFont.truetype("arial.ttf", 70)
              except:
                font_nombre = ImageFont.load_default()
                font_datos = ImageFont.load_default()
                font_grado = ImageFont.load_default()

              pos_grado = (150, 100)
              pos_nombre = (350, 650)
              pos_curp = (300, 1350)
              pos_nia = (300, 1480)
              pos_foto = (380, 780)

              draw.text(pos_grado, str(grado), fill="white", font=font_grado)
              draw.text(
                  pos_nombre,
                  str(nombre),
                  fill="black",
                  font=font_nombre,
                  anchor="mm",
              )
              draw.text(pos_curp, str(curp), fill="black", font=font_datos)
              draw.text(pos_nia, str(nia), fill="black", font=font_datos)

              ruta_foto = os.path.join("fotos", str(foto_filename))
              if os.path.exists(ruta_foto):
                foto_alumno = Image.open(ruta_foto).convert("RGB")
                foto_alumno = foto_alumno.resize((350, 350))
                base_img.paste(foto_alumno, pos_foto)

              temp_filename = f"credencial_{nia}.jpg"
              base_img.save(temp_filename)
              zip_file.write(temp_filename)

              if os.path.exists(temp_filename):
                os.remove(temp_filename)

              barra_progresso.progress((index + 1) / total_alumnos)

            st.success(
                f"¡Se han generado y empaquetado {total_alumnos} credenciales"
                " exitosamente!"
            )

          st.download_button(
              label="📦 Descargar ZIP con todas las credenciales",
              data=zip_buffer.getvalue(),
              file_name="credenciales_bachillerato_140.zip",
              mime="application/zip",
          )
    elif password_ingresada != "":
      st.sidebar.error("Contraseña incorrecta.")
      st.warning("🔒 Introduce la contraseña de administrador correcta.")
    else:
      st.info("Introduce la contraseña de administrador en la barra lateral.")
else:
  st.warning("No se encontró el archivo 'alumnos.csv'.")
