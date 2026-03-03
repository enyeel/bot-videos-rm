import os
import random
import shutil
import questionary # <--- LA MAGIA DEL MENÚ
from moviepy.editor import *
from modules import audio_engine, image_engine, gemini_engine

# --- CONFIGURACIÓN DE RUTAS ---
IMAGEMAGICK_PATH = r"C:\Program Files\ImageMagick-7.1.2-Q16-HDRI\magick.exe"
if os.path.exists(IMAGEMAGICK_PATH):
    from moviepy.config import change_settings
    change_settings({"IMAGEMAGICK_BINARY": IMAGEMAGICK_PATH})

# Rutas fijas
BASE_FOTOS = r"G:\My Drive\💻 my laptop 💻\IMPORTANTES\DESKTOP\trabs\tio b\lote\INVENTARIO RODRIGUEZ MOTORS"
TEMP_FOLDER = "./temp_assets"
MUSIC_FOLDER = "./assets/music"
FONT_PATH = "./assets/DecoWideJNL.ttf"
LOGO_PATH = "./assets/logo b.png"
LOCAL_CACHE_DIR = "./temp_cache"  # Caché local para fotos desde Google Drive (G:/)

# --- PARÁMETROS DE VIDEO (EDITABLES) ---
NUM_SLIDES = 10              # Número de slides de fotos del carro
DURACION_TOTAL_VIDEO = 25.0  # Duración total del video en segundos (slides + outro slide)
DURACION_OUTRO_SLIDE = 5.0   # Duración del slide negro con logo (el outro visual)
# Nota: la voz del outro puede ser más larga que DURACION_OUTRO_SLIDE.
# El audio del outro arranca DURACION_TOTAL_VIDEO - duracion_voz_outro segundos
# antes del fin del video, solapando los últimos slides de contenido.

# Asegurar directorios locales (BASE_FOTOS es Google Drive, no se crea)
if not os.path.exists(TEMP_FOLDER): os.makedirs(TEMP_FOLDER)


# --- HELPER: SELECCIONAR FOTOS (10 más recientes, con repetición si hay menos) ---
def _seleccionar_fotos(carpeta, n=NUM_SLIDES):
    """
    Devuelve exactamente n rutas de imagen desde carpeta.
    Prioriza las más recientes por fecha de modificación.
    Si hay menos de n fotos, repite cíclicamente hasta completar n.
    """
    EXTENSIONES = ('.jpg', '.jpeg', '.png', '.webp', '.bmp')
    archivos = [
        f for f in os.listdir(carpeta)
        if f.lower().endswith(EXTENSIONES)
    ]
    if not archivos:
        return []

    # Ordenar por fecha de modificación (más reciente primero)
    archivos.sort(
        key=lambda f: os.path.getmtime(os.path.join(carpeta, f)),
        reverse=True
    )

    # Tomar los primeros n (o repetir si hay menos)
    seleccionadas = []
    while len(seleccionadas) < n:
        seleccionadas.extend(archivos)
    seleccionadas = seleccionadas[:n]

    return [os.path.join(carpeta, f) for f in seleccionadas]


# --- MOTOR DE VIDEO (PARAMETRIZADO) ---
def armar_video(modelo, precio, features, carpeta_fotos_origen):
    print(f"\n🚀 INICIANDO PROTOCOLO: {modelo}")

    # Limpieza temp
    if os.path.exists(TEMP_FOLDER): shutil.rmtree(TEMP_FOLDER)

    # 0. CACHÉ LOCAL (copia fotos desde G:/ a disco local para evitar latencia de Drive)
    print("📦 Sincronizando fotos a caché local...")
    if os.path.exists(LOCAL_CACHE_DIR):
        shutil.rmtree(LOCAL_CACHE_DIR)
    os.makedirs(LOCAL_CACHE_DIR)

    # Seleccionar las N fotos más recientes (con repetición si hay menos de N)
    fotos_seleccionadas = _seleccionar_fotos(carpeta_fotos_origen, NUM_SLIDES)
    if not fotos_seleccionadas:
        print(f"❌ No encontré imágenes en {carpeta_fotos_origen}")
        shutil.rmtree(LOCAL_CACHE_DIR)
        return

    # Copiar al caché local con nombres únicos (para manejar repeticiones)
    for idx, ruta_origen in enumerate(fotos_seleccionadas):
        ext = os.path.splitext(ruta_origen)[1]
        nombre_destino = f"foto_{idx:02d}{ext}"
        shutil.copy2(ruta_origen, os.path.join(LOCAL_CACHE_DIR, nombre_destino))

    print(f"   ✅ {len(fotos_seleccionadas)} fotos en caché local ({LOCAL_CACHE_DIR})")

    carpeta_fotos = LOCAL_CACHE_DIR  # Redirigir al caché local en C:/

    try:
        # Calcular duración de slides de contenido
        duracion_slides_contenido = DURACION_TOTAL_VIDEO - DURACION_OUTRO_SLIDE
        # Palabras aproximadas para el guion de voz principal (≈2.5 palabras/seg)
        palabras_objetivo = int(duracion_slides_contenido * 2.5)

        # 1. GUIÓN IA (con duración objetivo)
        print("🤖 Generando guion de ventas...")
        script_ia = gemini_engine.generar_guion_venta(
            modelo, precio, features,
            tone="persuasivo",
            max_palabras=palabras_objetivo
        )
        print(f"   📜 Guion: {script_ia}")

        # 2. AUDIO
        voice_clip, voice_temp = audio_engine.crear_clip_voz(script_ia)
        if not voice_clip: return

        # 3. IMÁGENES (lee desde caché local, no desde G:/)
        lista_pares = image_engine.procesar_lote_imagenes(carpeta_fotos, TEMP_FOLDER)

        # 4. ENSAMBLAJE VISUAL
        print("🎬 Ensamblando video...")
        crossfade = 0.5
        n_slides = len(lista_pares)
        # Distribuir duracion_slides_contenido entre los N slides
        duracion_foto = (duracion_slides_contenido + (crossfade * (n_slides - 1))) / n_slides

        clips = []
        for bg_path, fg_path in lista_pares:
            bg = ImageClip(bg_path).set_duration(duracion_foto)
            fg = ImageClip(fg_path).set_duration(duracion_foto).set_position("center")
            base = ColorClip(size=(1080,1920), color=(0,0,0)).set_duration(duracion_foto)
            slide = CompositeVideoClip([base, bg, fg], size=(1080,1920))
            if len(clips) > 0: slide = slide.crossfadein(crossfade)
            clips.append(slide)

        video_base = concatenate_videoclips(clips, method="compose", padding=-crossfade)

        # 5. OVERLAYS (TEXTOS NEON)
        print("🎨 Generando textos neón...")
        # Modelo
        arr_modelo = image_engine.generar_texto_neon(
            modelo, 90, image_engine.COLOR_TXT_MODELO, image_engine.COLOR_GLOW_MODELO, FONT_PATH, max_width=900
        )
        t_modelo = ImageClip(arr_modelo).set_duration(video_base.duration).set_position(('center', 150))

        # Precio
        arr_precio = image_engine.generar_texto_neon(
            precio, 100, image_engine.COLOR_TXT_PRECIO, image_engine.COLOR_GLOW_PRECIO, FONT_PATH
        )
        t_precio = ImageClip(arr_precio).set_duration(video_base.duration).set_position(('center', 1450))

        # 6. OUTRO
        print("🎬 Generando outro...")
        outro_voice_clip, outro_voice_temp = audio_engine.crear_clip_voz(
            image_engine.OUTRO_VOICE_SCRIPT,
            archivo_temporal="temp_outro_voice.mp3"
        )

        arr_outro = image_engine.generar_slide_outro(LOGO_PATH, FONT_PATH)
        # El slide negro dura exactamente DURACION_OUTRO_SLIDE
        outro_bg = ColorClip(size=(1080, 1920), color=(0, 0, 0)).set_duration(DURACION_OUTRO_SLIDE)
        outro_fg = ImageClip(arr_outro).set_duration(DURACION_OUTRO_SLIDE).set_position("center")
        outro_clip = CompositeVideoClip([outro_bg, outro_fg], size=(1080, 1920))
        outro_clip = outro_clip.crossfadein(0.5)

        # 7. RENDER FINAL
        parte_visual_main = CompositeVideoClip([video_base, t_modelo, t_precio], size=(1080,1920))
        video_completo = concatenate_videoclips(
            [parte_visual_main, outro_clip], method="compose", padding=-0.5
        )

        # --- AUDIO: voz outro solapada sobre los últimos slides + slide outro ---
        # La voz del outro arranca en: duracion_total - duracion_voz_outro
        # Así cubre los últimos segundos de slides de contenido + el slide negro
        from moviepy.editor import concatenate_audioclips, CompositeAudioClip

        duracion_total_real = video_completo.duration

        if outro_voice_clip:
            outro_voz_dur = outro_voice_clip.duration
            # Inicio del audio outro: al final del video menos la duración de la voz outro
            outro_audio_start = max(0.0, duracion_total_real - outro_voz_dur)
            outro_voice_delayed = outro_voice_clip.set_start(outro_audio_start)
            # Voz principal corre desde 0
            audio_voces = CompositeAudioClip([voice_clip, outro_voice_delayed])
        else:
            audio_voces = voice_clip

        audio_final = audio_engine.mezclar_audio_final(audio_voces, MUSIC_FOLDER, duracion_total_real)
        video_final = video_completo.set_audio(audio_final)

        # 8. GUARDAR EN LA CARPETA ORIGEN (en G:/)
        nombre_archivo = f"{modelo.replace(' ', '_')}_video.mp4"
        path_final = os.path.join(carpeta_fotos_origen, nombre_archivo)

        print(f"⚡ RENDERIZANDO: {nombre_archivo}")
        video_final.write_videofile(
            path_final, fps=24, codec="libx264", audio_codec="aac", threads=4, logger=None
        )

        # Limpieza de clips y archivos de audio temporales
        voice_clip.close()
        if outro_voice_clip: outro_voice_clip.close()
        if os.path.exists(TEMP_FOLDER): shutil.rmtree(TEMP_FOLDER)
        try: os.remove(voice_temp)
        except: pass
        try: os.remove(outro_voice_temp)
        except: pass

        print(f"\n✅ ¡LISTO PAPÁ! Video guardado en: {path_final}")
        os.startfile(path_final)  # Abre el video automáticamente en Windows

    finally:
        # Limpieza robusta del caché local (se ejecuta siempre, incluso si hay error)
        if os.path.exists(LOCAL_CACHE_DIR):
            shutil.rmtree(LOCAL_CACHE_DIR)
            print("🗑️  Caché local limpiada.")


# --- MENÚ INTERACTIVO ---
def main_menu():
    print("\n" + "="*40)
    print("   👑 RODRIGUEZ MOTORS AI STUDIO v1.0 👑")
    print("="*40 + "\n")

    # 1. Escanear carpetas disponibles en G:/
    carpetas = [d for d in os.listdir(BASE_FOTOS) if os.path.isdir(os.path.join(BASE_FOTOS, d))]

    if not carpetas:
        print(f"❌ No encontré carpetas en {BASE_FOTOS}. Mete fotos ahí primero, Rey.")
        return

    # 2. Selección con Flechitas
    carro_seleccionado = questionary.select(
        "🚗 ¿Qué nave vamos a vender hoy?",
        choices=carpetas
    ).ask()

    if not carro_seleccionado: return  # Si cancela

    # 3. Input de Precio
    precio_input = questionary.text(
        f"💰 ¿En cuánto sale el {carro_seleccionado}? (Ej: $310,000)",
        validate=lambda text: True if len(text) > 0 else "Ponle precio wey"
    ).ask()

    # 4. Investigación de Features con IA
    features_ia = gemini_engine.obtener_features_ia(carro_seleccionado)

    # 5. Confirmación/Edición de Features
    features_finales = questionary.text(
        "📝 Características detectadas (Edita si quieres):",
        default=features_ia
    ).ask()

    # 6. Confirmación Final
    confirmacion = questionary.confirm(
        f"¿Todo listo? Generar video para {carro_seleccionado}..."
    ).ask()

    if confirmacion:
        ruta_fotos = os.path.join(BASE_FOTOS, carro_seleccionado)
        armar_video(carro_seleccionado, precio_input, features_finales, ruta_fotos)
    else:
        print("Cancelado. Aquí no pasó nada.")


if __name__ == "__main__":
    while True:
        main_menu()
        # Preguntar si quiere hacer otro
        otro = questionary.confirm("¿Hacemos otro video?", default=False).ask()
        if not otro:
            print("👋 ¡A josear se ha dicho!")
            break
