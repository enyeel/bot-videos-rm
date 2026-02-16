import os
import random # <--- IMPORTANTE
import asyncio
import edge_tts
from moviepy.editor import AudioFileClip, CompositeAudioClip
from moviepy.audio.fx.all import audio_fadeout, audio_fadein

# --- CONFIGURACIÓN INTERNA ---
VOICE_ID = "es-MX-DaliaNeural"
RATE = "+10%"
VOLUMEN_MUSICA = 0.20

# --- HELPER: DJ AUTOMÁTICO ---
def seleccionar_musica_random(ruta_musica):
    """
    Si ruta_musica es una carpeta, elige un MP3 al azar.
    Si es un archivo, usa ese archivo.
    """
    if os.path.isfile(ruta_musica):
        return ruta_musica
    
    if os.path.isdir(ruta_musica):
        canciones = [f for f in os.listdir(ruta_musica) if f.endswith(('.mp3', '.wav'))]
        if canciones:
            elegida = random.choice(canciones)
            print(f"🎵 DJ Bot seleccionó: {elegida}")
            return os.path.join(ruta_musica, elegida)
        else:
            print("⚠️ La carpeta de música está vacía.")
            return None

    print(f"⚠️ No encontré música en: {ruta_musica}")
    return None

# --- GENERACIÓN DE VOZ (TTS) ---
async def _generar_voz_async(texto, archivo_salida):
    communicate = edge_tts.Communicate(texto, VOICE_ID, rate=RATE)
    await communicate.save(archivo_salida)

def crear_clip_voz(texto, archivo_temporal="temp_voice.mp3"):
    print(f"🎤 Generando TTS...")
    try:
        asyncio.run(_generar_voz_async(texto, archivo_temporal))
        voice_clip = AudioFileClip(archivo_temporal)
        return voice_clip, archivo_temporal
    except Exception as e:
        print(f"❌ Error audio: {e}")
        return None, None

# --- MEZCLADORA FINAL ---
def mezclar_audio_final(voice_clip, ruta_musica, duracion_total, fade_time=2):
    print("🎚️ Mezclando audio final...")
    
    # 1. El DJ elige la canción
    archivo_musical = seleccionar_musica_random(ruta_musica)

    # 2. Procesamos la música si existe
    if archivo_musical and os.path.exists(archivo_musical):
        try:
            music = AudioFileClip(archivo_musical)
            
            # Si la canción es más corta que el video, la loopeamos (repetimos)
            if music.duration < duracion_total:
                music = music.loop(duration=duracion_total)
            else:
                # Si es más larga, agarramos un pedazo random o desde el inicio
                # (Para simplificar, desde el inicio, pero podríamos hacer random start)
                music = music.subclip(0, duracion_total)
            
            music = music.volumex(VOLUMEN_MUSICA)
            music = music.fx(audio_fadeout, fade_time)
            music = music.fx(audio_fadein, 1)
            
            # Mezcla
            return CompositeAudioClip([music, voice_clip.set_start(0)])
        except Exception as e:
            print(f"⚠️ Error procesando música: {e}. Va sin fondo.")
            return voice_clip
    else:
        print("⚠️ No hay música de fondo. Video a capella.")
        return voice_clip