from moviepy.editor import *
from modules import image_engine, audio_engine
import os

def crear_video_catalogo():
    ROOT_FOTOS = "./assets/fotos_entrada"
    clips = []
    
    # 1. INTRO
    txt_intro = image_engine.generar_texto_neon("DISPONIBLES\nESTA SEMANA", 100, "white", "#00fffa")
    intro_clip = ImageClip(txt_intro).set_duration(2).set_position("center")
    # Ponle un fondo negro o de color
    bg_intro = ColorClip(size=(1080,1920), color=(20,20,20)).set_duration(2)
    clips.append(CompositeVideoClip([bg_intro, intro_clip]))

    # 2. BUCLE DE CARROS
    carros = [d for d in os.listdir(ROOT_FOTOS) if os.path.isdir(os.path.join(ROOT_FOTOS, d))]
    
    for carro in carros:
        print(f"🚗 Procesando flash: {carro}")
        path_carro = os.path.join(ROOT_FOTOS, carro)
        fotos = [f for f in os.listdir(path_carro) if f.endswith(('jpg', 'png'))]
        
        if fotos:
            # Usamos la primera foto
            img_path = os.path.join(path_carro, fotos[0])
            
            # Usamos tu motor de imagen existente para hacer el slide bonito
            # (Tendrías que adaptar procesar_lote para que acepte una sola foto o hacerlo manual aqui)
            # ... Lógica simplificada ...
            
            # Generamos texto neon con el nombre del carro
            txt_neon = image_engine.generar_texto_neon(carro, 80, "yellow", "red", max_width=900)
            txt_clip = ImageClip(txt_neon).set_position(('center', 1400)).set_duration(1.5)
            
            # Aquí montarías el slide (Fondo blur + Foto + Texto)
            # slide = ...
            
            clips.append(slide) # Slide dura 1.5s

    # 3. OUTRO (Tu logo)
    # ... (Usas tu función de outro existente)

    # 4. CONCATENAR
    video_final = concatenate_videoclips(clips, method="compose")
    
    # 5. MÚSICA (Sin voz)
    # ... (Usas audio_engine para ponerle un trap movido)

    video_final.write_videofile("catalogo_semanal.mp4", fps=24)