import os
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
BASE_FOTOS = "./assets/fotos_entrada" # <--- AQUÍ PONES TUS CARPETAS DE CARROS
TEMP_FOLDER = "./temp_assets"
OUTPUT_FOLDER = "./videos_generados"
MUSIC_FOLDER = "./assets/music"
FONT_PATH = "./assets/DecoWideJNL.ttf"
LOGO_PATH = "./assets/logo b.png"

# Asegurar directorios
if not os.path.exists(OUTPUT_FOLDER): os.makedirs(OUTPUT_FOLDER)
if not os.path.exists(BASE_FOTOS): os.makedirs(BASE_FOTOS)

# --- MOTOR DE VIDEO (PARAMETRIZADO) ---
def armar_video(modelo, precio, features, carpeta_fotos):
    print(f"\n🚀 INICIANDO PROTOCOLO: {modelo}")
    
    # Limpieza temp
    if os.path.exists(TEMP_FOLDER): shutil.rmtree(TEMP_FOLDER)

    # 1. GUIÓN IA
    print("🤖 Generando guion de ventas...")
    script_ia = gemini_engine.generar_guion_venta(modelo, precio, features, tone="persuasivo")
    print(f"   📜 Guion: {script_ia}")

    # 2. AUDIO
    voice_clip, voice_temp = audio_engine.crear_clip_voz(script_ia)
    if not voice_clip: return

    # 3. IMÁGENES
    lista_pares = image_engine.procesar_lote_imagenes(carpeta_fotos, TEMP_FOLDER)
    
    # 4. ENSAMBLAJE VISUAL
    print("🎬 Ensamblando video...")
    crossfade = 0.5
    duracion_foto = (voice_clip.duration + (crossfade * (len(lista_pares) - 1))) / len(lista_pares)
    duracion_foto += 0.2 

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
    outro_duracion = outro_voice_clip.duration + 0.5 if outro_voice_clip else 5.0
    outro_bg = ColorClip(size=(1080, 1920), color=(0, 0, 0)).set_duration(outro_duracion)
    outro_fg = ImageClip(arr_outro).set_duration(outro_duracion).set_position("center")
    outro_clip = CompositeVideoClip([outro_bg, outro_fg], size=(1080, 1920))
    outro_clip = outro_clip.crossfadein(0.5)

    # 7. RENDER FINAL
    parte_visual_main = CompositeVideoClip([video_base, t_modelo, t_precio], size=(1080,1920))
    video_completo = concatenate_videoclips([parte_visual_main, outro_clip], method="compose", padding=-0.5)

    # Audio: voz principal + voz outro concatenadas, música sobre todo
    from moviepy.editor import concatenate_audioclips
    if outro_voice_clip:
        voz_completa = concatenate_audioclips([voice_clip, outro_voice_clip.set_start(0)])
    else:
        voz_completa = voice_clip

    audio_final = audio_engine.mezclar_audio_final(voz_completa, MUSIC_FOLDER, video_completo.duration)
    video_final = video_completo.set_audio(audio_final)

    nombre_archivo = f"{modelo.replace(' ', '_')}_video.mp4"
    path_final = os.path.join(OUTPUT_FOLDER, nombre_archivo)

    print(f"⚡ RENDERIZANDO: {nombre_archivo}")
    video_final.write_videofile(path_final, fps=24, codec="libx264", audio_codec="aac", threads=4, logger=None)

    # Limpieza
    voice_clip.close()
    if outro_voice_clip: outro_voice_clip.close()
    if os.path.exists(TEMP_FOLDER): shutil.rmtree(TEMP_FOLDER)
    try: os.remove(voice_temp)
    except: pass
    try: os.remove(outro_voice_temp)
    except: pass
    
    print(f"\n✅ ¡LISTO PAPÁ! Video guardado en: {path_final}")
    os.startfile(path_final) # <--- ESTO ABRE EL VIDEO AUTOMÁTICAMENTE EN WINDOWS

# --- MENÚ INTERACTIVO (LA DEMO) ---
def main_menu():
    print("\n" + "="*40)
    print("   👑 RODRIGUEZ MOTORS AI STUDIO v1.0 👑")
    print("="*40 + "\n")

    # 1. Escanear carpetas disponibles
    carpetas = [d for d in os.listdir(BASE_FOTOS) if os.path.isdir(os.path.join(BASE_FOTOS, d))]
    
    if not carpetas:
        print(f"❌ No encontré carpetas en {BASE_FOTOS}. Mete fotos ahí primero, Rey.")
        return

    # 2. Selección con Flechitas
    carro_seleccionado = questionary.select(
        "🚗 ¿Qué nave vamos a vender hoy?",
        choices=carpetas
    ).ask()

    if not carro_seleccionado: return # Si cancela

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