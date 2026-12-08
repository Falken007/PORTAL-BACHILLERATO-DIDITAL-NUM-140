import io
import os
import unicodedata
import zipfile
from PIL import Image, ImageDraw, ImageFont, ImageOps
import pandas as pd
import streamlit as st

# Configuración de la página
st.set_page_config(
    page_title="Portal Escolar - Bachillerato Num. 140", page_icon="🎓"
)

st.title("Portal Escolar Digital")
st.markdown("### Bachillerato Digital Núm. 140 (Santa Cruz Alpuyeca)")


def normalizar_texto(valor):
  texto = "" if valor is None else str(valor)
  return unicodedata.normalize("NFC", texto).strip()


def leer_csv_seguro(ruta):
  for enc in ("utf-8-sig", "latin-1", "cp1252"):
    try:
      df = pd.read_csv(ruta, dtype=str, encoding=enc)
      for col in df.columns:
        df[col] = (
            df[col]
            .fillna("")
            .astype(str)
            .apply(
                lambda x: normalizar_texto(
                    x.encode("utf-8", errors="replace").decode("utf-8")
                )
            )
        )
      return df
    except UnicodeDecodeError:
      continue
  return pd.read_csv(ruta, dtype=str, encoding="utf-8", errors="replace")


def fuente_soporta_enie(fuente):
  try:
    mask_n = fuente.getmask("N")
    mask_enie = fuente.getmask("Ñ")
    return mask_enie.size > (0, 0) and mask_enie.size != mask_n.size
  except Exception:
    return True


def cargar_fuente(tamano, bold=True):
  candidatos_locales = (
      [
          "fuente_bold.ttf",
          "DejaVuSans-Bold.ttf",
          "Roboto-Bold.ttf",
          "arialbd.ttf",
          "arial.ttf",
      ]
      if bold
      else [
          "fuente.ttf",
          "DejaVuSans.ttf",
          "Roboto-Regular.ttf",
          "arial.ttf",
      ]
  )

  candidatos_sistema = (
      [
          "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
          "C:/Windows/Fonts/arialbd.ttf",
          "C:/Windows/Fonts/calibrib.ttf",
          "C:/Windows/Fonts/arial.ttf",
      ]
      if bold
      else [
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
          "C:/Windows/Fonts/arial.ttf",
          "C:/Windows/Fonts/calibri.ttf",
      ]
  )

  for ruta in candidatos_locales + candidatos_sistema:
    if os.path.exists(ruta):
      try:
        fuente = ImageFont.truetype(ruta, tamano)
        if fuente_soporta_enie(fuente):
          return fuente
      except Exception:
        continue

  try:
    return ImageFont.load_default(size=tamano)
  except TypeError:
    return ImageFont.load_default()


def ajustar_fuente_en_sector(
    draw, texto, ancho_max, tam_max=68, tam_min=34, bold=True
):
  texto_limpio = normalizar_texto(texto)
  for tam in range(tam_max, tam_min - 1, -2):
    fuente = cargar_fuente(tam, bold=bold)
    bbox = draw.textbbox((0, 0), texto_limpio, font=fuente)
    ancho_texto = bbox[2] - bbox[0]
    if ancho_texto <= ancho_max:
      return fuente
  return cargar_fuente(tam_min, bold=bold)


# 1. Cargar bases de datos
@st.cache_data
def cargar_datos():
  df_alumnos = (
      leer_csv_seguro("alumnos.csv") if os.path.exists("alumnos.csv") else None
  )
  df_calif = (
      leer_csv_seguro("calificaciones.csv")
      if os.path.exists("calificaciones.csv")
      else None
  )
  return df_alumnos, df_calif


# 2. Generar credencial calibrada para 1632 x 2586 px
def generar_credencial(alumno_row, plantilla_path="plantilla_credencial.jpg"):
  nombre = normalizar_texto(alumno_row["Nombre"])
  grado = normalizar_texto(alumno_row["Grado"])
  curp = normalizar_texto(alumno_row["CURP"])
  nia = normalizar_texto(alumno_row["NIA"])
  foto_filename = normalizar_texto(alumno_row["Foto"])

  base_img = Image.open(plantilla_path).convert("RGB")
  draw = ImageDraw.Draw(base_img)

  font_grado = cargar_fuente(100, bold=True)
  font_datos = cargar_fuente(62, bold=True)

  # Ancho máximo del sector del nombre: 1120 px
  ancho_sector_nombre = 1120
  font_nombre = ajustar_fuente_en_sector(
      draw,
      nombre,
      ancho_max=ancho_sector_nombre,
      tam_max=68,
      tam_min=34,
      bold=True,
  )

  # Coordenadas calibradas para 1632 x 2586
  pos_grado = (35, 150)
  pos_nombre = (900, 880)
  pos_curp = (640, 2070)
  pos_nia = (560, 2280)
  pos_foto = (505, 1065)
  tam_foto = 810

  # Insertar fotografía con recorte circular limpio
  ruta_foto = os.path.join("fotos", foto_filename)
  if foto_filename and os.path.exists(ruta_foto):
    foto_alumno = Image.open(ruta_foto).convert("RGB")
    foto_cuadrada = ImageOps.fit(
        foto_alumno, (tam_foto, tam_foto), method=Image.Resampling.LANCZOS
    )

    mascara = Image.new("L", (tam_foto, tam_foto), 0)
    draw_mask = ImageDraw.Draw(mascara)
    draw_mask.ellipse((0, 0, tam_foto, tam_foto), fill=255)

    base_img.paste(foto_cuadrada, pos_foto, mascara)

  # Escribir datos en la credencial
  draw.text(pos_grado, grado, fill="white", font=font_grado)
  draw.text(pos_nombre, nombre, fill="#111827", font=font_nombre, anchor="mm")
  draw.text(pos_curp, curp, fill="#111827", font=font_datos)
  draw.text(pos_nia, nia, fill="#111827", font=font_datos)

  return base_img


df_alumnos, df_calif = cargar_datos()

if df_alumnos is not None:
  st.sidebar.header("Menú de Navegación")
  modo = st.sidebar.radio(
      "Selecciona el modo:", ["Acceso Alumnos", "Panel Administrativo (ZIP)"]
  )

  # --- MODO 1: ACCESO DE ALUMNOS ---
  if modo == "Acceso Alumnos":
    st.sidebar.subheader("Consulta de Alumno")
    nia_ingresado = st.sidebar.text_input("Ingresa tu número de NIA")

    if nia_ingresado:
      nia_limpio = normalizar_texto(nia_ingresado)
      alumno = df_alumnos[df_alumnos["NIA"].str.strip() == nia_limpio]

      if not alumno.empty:
        fila_alumno = alumno.iloc[0]
        nombre = fila_alumno["Nombre"]
        grado = fila_alumno["Grado"]
        curp = fila_alumno["CURP"]
        nia = fila_alumno["NIA"]

        st.sidebar.success(f"¡Bienvenido/a, {nombre}!")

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
            credencial_img = generar_credencial(fila_alumno, plantilla_path)
            st.image(
                credencial_img,
                caption="Credencial Oficial Generada",
                use_container_width=True,
            )

            img_buffer = io.BytesIO()
            credencial_img.save(img_buffer, format="JPEG", quality=95)

            st.download_button(
                label="📥 Descargar mi credencial",
                data=img_buffer.getvalue(),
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
            calif_alumno = df_calif[df_calif["NIA"].str.strip() == nia_limpio]

            if not calif_alumno.empty:
              tabla_mostrar = calif_alumno.drop(columns=["NIA"])
              st.dataframe(tabla_mostrar, use_container_width=True)

              csv_boleta = tabla_mostrar.to_csv(index=False).encode("utf-8-sig")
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
              nia = normalizar_texto(row["NIA"])
              credencial_img = generar_credencial(row, plantilla_path)

              img_bytes = io.BytesIO()
              credencial_img.save(img_bytes, format="JPEG", quality=95)
              zip_file.writestr(f"credencial_{nia}.jpg", img_bytes.getvalue())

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
