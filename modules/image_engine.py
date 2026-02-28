import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

# --- CONFIGURACIÓN ---
W_VIDEO, H_VIDEO = 1080, 1920

# --- COLORES PERSONALIZADOS ---
# Modelo: Texto Gris Oscuro (#706f6f) con Neon Blanco (#ffffff)
COLOR_TXT_MODELO = "#e0e0e0"
COLOR_GLOW_MODELO = "#ffffff"

# Precio: Texto Rojo Claro (#ffcccc) con Neon Rojo Intenso (#ff0000)
COLOR_TXT_PRECIO = "#ffcccc"
COLOR_GLOW_PRECIO = "#ff0000"

# --- HELPER: WORD WRAP (AJUSTE DE LÍNEAS) ---
def _wrap_text(text, font, max_width):
    lines = []
    # Si el texto ya cabe, vámonos rápido
    if font.getlength(text) <= max_width:
        return [text]

    words = text.split(' ')
    current_line = []
    
    for word in words:
        # Probamos agregar la palabra a la línea actual
        test_line = ' '.join(current_line + [word])
        w = font.getlength(test_line)
        
        if w <= max_width:
            current_line.append(word)
        else:
            # Si no cabe, guardamos la línea actual y empezamos nueva
            if current_line:
                lines.append(' '.join(current_line))
                current_line = [word]
            else:
                # Caso raro: una sola palabra es más larga que el ancho (la cortamos igual)
                lines.append(word)
                current_line = []
    
    if current_line:
        lines.append(' '.join(current_line))
        
    return lines

# --- HELPER: REDONDEAR ESQUINAS ---
def _add_corners(im, rad):
    circle = Image.new('L', (rad * 2, rad * 2), 0)
    draw = ImageDraw.Draw(circle)
    draw.ellipse((0, 0, rad * 2, rad * 2), fill=255)
    alpha = Image.new('L', im.size, 255)
    w, h = im.size
    alpha.paste(circle.crop((0, 0, rad, rad)), (0, 0))
    alpha.paste(circle.crop((0, rad, rad, rad * 2)), (0, h - rad))
    alpha.paste(circle.crop((rad, 0, rad * 2, rad)), (w - rad, 0))
    alpha.paste(circle.crop((rad, rad, rad * 2, rad * 2)), (w - rad, h - rad))
    im.putalpha(alpha)
    return im

# --- 1. PROCESADOR DE FOTOS (BATCH) ---
def procesar_lote_imagenes(folder_origen, folder_temp):
    """
    Toma una carpeta de fotos y genera pares (Fondo Blur, Frente Redondeado)
    en la carpeta temporal.
    Devuelve: Lista de tuplas [(path_bg, path_fg), ...]
    """
    if not os.path.exists(folder_temp):
        os.makedirs(folder_temp)
    
    image_files = [f for f in os.listdir(folder_origen) if f.lower().endswith(('.jpg', '.png', '.jpeg'))]
    pares_procesados = []

    print(f"🎨 ImageEngine: Procesando {len(image_files)} imágenes...")

    for i, img_name in enumerate(image_files):
        path_origen = os.path.join(folder_origen, img_name)
        
        # Nombres de salida
        path_bg = os.path.join(folder_temp, f"bg_{i}.jpg")
        path_fg = os.path.join(folder_temp, f"fg_{i}.png") # PNG para transparencia

        try:
            with Image.open(path_origen) as img:
                img = img.convert("RGB")

                # --- A. CREAR FONDO (BACKGROUND) ---
                # 1. Resize para llenar altura (1920)
                ratio = H_VIDEO / img.height
                new_w = int(img.width * ratio)
                bg_img = img.resize((new_w, H_VIDEO), Image.LANCZOS)
                
                # 2. Crop del centro (1080 ancho)
                left = (bg_img.width - W_VIDEO) / 2
                bg_img = bg_img.crop((left, 0, left + W_VIDEO, H_VIDEO))
                
                # 3. Blur Fuerte
                bg_img = bg_img.filter(ImageFilter.GaussianBlur(radius=25))
                
                # 4. Oscurecer (Hack: pegar una capa negra semitransparente encima)
                overlay = Image.new('RGBA', bg_img.size, (0, 0, 0, 100)) # 100/255 de opacidad
                bg_img.paste(overlay, (0,0), overlay)
                bg_img = bg_img.convert("RGB") # Regresar a JPG ligero
                bg_img.save(path_bg, quality=85)

                # --- B. CREAR FRENTE (FOREGROUND) ---
                # 1. Resize ancho 1000 (dejando margenes)
                target_w = 1000
                ratio_fg = target_w / img.width
                new_h = int(img.height * ratio_fg)
                fg_img = img.resize((target_w, new_h), Image.LANCZOS)
                
                # 2. Esquinas Redondeadas (Radio 50)
                fg_img = _add_corners(fg_img, 50)
                fg_img.save(path_fg, format="PNG")

                pares_procesados.append((path_bg, path_fg))
        except Exception as e:
            print(f"⚠️ Error procesando imagen {img_name}: {e}")

    return pares_procesados

# --- 2. GENERADOR DE TEXTO NEON (AHORA CON MULTILINEA) ---
def generar_texto_neon(texto, size, color_texto, color_glow, font_path="assets/DecoWideJNL.ttf", max_width=900):
    """
    Genera texto neon, ajustando a 2 líneas si es necesario.
    """
    try:
        font = ImageFont.truetype(font_path, size)
    except:
        print(f"⚠️ Fuente no encontrada: {font_path}")
        font = ImageFont.load_default()

    # 1. Calcular líneas
    lines = _wrap_text(texto, font, max_width)
    
    # 2. Calcular dimensiones del canvas necesario
    # Altura de una línea (ascent + descent)
    ascent, descent = font.getmetrics()
    line_height = ascent + descent + 20 # 20px de espacio entre líneas
    total_h = line_height * len(lines)
    # Agregamos padding para el glow (blur)
    padding = 60 
    
    W, H = 1080, total_h + (padding * 2)
    
    # 3. Crear Canvas
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Preparamos capas para Glow y Texto
    glow_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_canvas)
    
    text_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_canvas)

    # 4. Dibujar línea por línea
    current_y = padding # Empezamos dejando espacio arriba
    
    for line in lines:
        # Calcular ancho de ESTA línea para centrarla
        line_w = font.getlength(line)
        x = (W - line_w) / 2
        
        # --- DIBUJAR GLOW ---
        stroke = 8
        glow_draw.text((x, current_y), line, font=font, fill=color_glow, stroke_width=stroke, stroke_fill=color_glow)
        
        # --- DIBUJAR TEXTO ---
        text_draw.text((x, current_y), line, font=font, fill=color_texto)
        
        current_y += line_height

    # 5. Aplicar Blur al Glow
    glow_canvas = glow_canvas.filter(ImageFilter.GaussianBlur(radius=15))

    # 6. Fusión
    final = Image.alpha_composite(glow_canvas, text_canvas)
    
    return np.array(final)

# --- 3. GENERADOR DE SLIDE OUTRO ---
# Textos cortos para el slide (el font es de display, no de cuerpo)
OUTRO_KEYPOINTS = [
    "60% DE ENGANCHE\nA 6 MESES",
    "MENSUALIDADES\n+$15,000",
    "SIN BURÓ\nDE CRÉDITO",
]

OUTRO_VOICE_SCRIPT = (
    "Financiamiento con sesenta por ciento de enganche a seis meses. "
    "Mejoramos tu enganche con mensualidades mayores a quince mil. "
    "Trato directo con nosotros, sin checar buró de crédito."
)

def generar_slide_outro(logo_path, font_path, keypoints=None):
    """
    Genera el slide de outro como numpy array RGBA (1080x1920).
    - Fondo negro
    - Logo centrado en la parte superior
    - Lista de keypoints con checkmark, estilo neon blanco
    """
    if keypoints is None:
        keypoints = OUTRO_KEYPOINTS

    W, H = W_VIDEO, H_VIDEO
    slide = Image.new("RGBA", (W, H), (0, 0, 0, 255))

    # --- LOGO (zona superior: 0 a H//2) ---
    top_zone_h = H // 2   # 960px
    try:
        logo = Image.open(logo_path).convert("RGBA")
        # Escalar logo a 500px de ancho
        logo_target_w = 500
        logo_ratio = logo_target_w / logo.width
        logo_h = int(logo.height * logo_ratio)
        logo = logo.resize((logo_target_w, logo_h), Image.LANCZOS)
        logo_x = (W - logo_target_w) // 2
        logo_y = (top_zone_h - logo_h) // 2   # centrado en la zona superior
        slide.paste(logo, (logo_x, logo_y), logo)
    except Exception as e:
        print(f"⚠️ No se pudo cargar el logo: {e}")
        logo_h = 0
        logo_y = 0
        top_zone_h = H // 2

    # --- KEYPOINTS CON CHECKMARK ---
    # Usamos dos fuentes: DecoWideJNL para el texto, y una fuente del sistema para el checkmark
    try:
        font_kp = ImageFont.truetype(font_path, 38)
    except:
        font_kp = ImageFont.load_default()

    # Fuente de sistema para el checkmark (soporta Unicode)
    checkmark_font = None
    for sys_font in [
        "C:/Windows/Fonts/seguisym.ttf",   # Segoe UI Symbol
        "C:/Windows/Fonts/segoeui.ttf",    # Segoe UI
        "C:/Windows/Fonts/arial.ttf",
    ]:
        try:
            checkmark_font = ImageFont.truetype(sys_font, 42)
            break
        except:
            continue
    if checkmark_font is None:
        checkmark_font = font_kp  # fallback

    # Capas para glow + texto
    glow_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_canvas)
    text_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_canvas)

    line_spacing = 14
    checkmark = "✓"
    checkmark_gap = 16
    kp_gap = 60  # espacio extra entre keypoints
    left_margin = 80  # margen izquierdo fijo para todo el bloque
    max_text_w = W - left_margin * 2  # ancho disponible para el texto

    ascent, descent = font_kp.getmetrics()
    line_h = ascent + descent + line_spacing

    # Colores mejorados: texto cálido, glow azul suave
    COLOR_TEXT = "#f5f0e8"
    COLOR_GLOW = "#88ccff"

    # Pre-procesar todas las líneas de cada keypoint
    ck_w = checkmark_font.getlength(checkmark)
    x_checkmark = left_margin                    # posición fija del checkmark
    x_text = left_margin + ck_w + checkmark_gap  # posición fija del texto (igual para todas las líneas)

    all_blocks = []
    for kp in keypoints:
        raw_lines = kp.split("\n")
        lines = []
        for raw in raw_lines:
            lines.extend(_wrap_text(raw, font_kp, max_text_w - ck_w - checkmark_gap))
        all_blocks.append(lines)

    # Centrar el bloque de keypoints en la zona inferior (H//2 a H)
    total_lines = sum(len(b) for b in all_blocks)
    total_gaps = kp_gap * (len(all_blocks) - 1)
    total_block_h = total_lines * line_h + total_gaps

    bottom_zone_start = top_zone_h   # 960
    bottom_zone_h = H - bottom_zone_start  # 960
    padding = (bottom_zone_h - total_block_h) // 2
    start_y = bottom_zone_start + padding

    for lines in all_blocks:
        for i, line in enumerate(lines):
            if i == 0:
                # Checkmark solo en la primera línea, posición fija
                glow_draw.text(
                    (x_checkmark, start_y), checkmark, font=checkmark_font,
                    fill="#00ff88", stroke_width=5, stroke_fill="#00ff88"
                )
                text_draw.text((x_checkmark, start_y), checkmark, font=checkmark_font, fill="#aaffcc")

            # Texto siempre en x_text fijo — alineación perfecta
            glow_draw.text(
                (x_text, start_y), line, font=font_kp,
                fill=COLOR_GLOW, stroke_width=5, stroke_fill=COLOR_GLOW
            )
            text_draw.text((x_text, start_y), line, font=font_kp, fill=COLOR_TEXT)

            start_y += line_h

        start_y += kp_gap

    # Blur del glow
    glow_canvas = glow_canvas.filter(ImageFilter.GaussianBlur(radius=12))

    # Fusión sobre el slide
    text_layer = Image.alpha_composite(glow_canvas, text_canvas)
    slide = Image.alpha_composite(slide, text_layer)

    return np.array(slide)


# --- 🧪 ZONA DE TESTEO UNITARIO ---
if __name__ == "__main__":
    print("🧪 PROBANDO IMAGE ENGINE V2...")
    
    # Prueba de Multilínea
    texto_largo = "Volkswagen Jetta 2021 Sportline Turbo"
    print(f"   -> Generando: {texto_largo}")
    
    arr = generar_texto_neon(texto_largo, 90, COLOR_TXT_MODELO, COLOR_GLOW_MODELO, "./assets/DecoWideJNL.ttf", max_width=850)
    Image.fromarray(arr).save("tests/test_multilinea.png")
    print("   💾 Guardado 'test/test_multilinea.png'")
    
    # Prueba de Precio
    print("   -> Generando Precio...")
    arr_p = generar_texto_neon("$310,000", 110, COLOR_TXT_PRECIO, COLOR_GLOW_PRECIO, "./assets/DecoWideJNL.ttf")
    Image.fromarray(arr_p).save("tests/test_precio.png")
    print("   💾 Guardado 'test/test_precio.png'")

    # Prueba de Outro
    print("   -> Generando Slide Outro...")
    arr_outro = generar_slide_outro("./assets/logo b.png", "./assets/DecoWideJNL.ttf")
    Image.fromarray(arr_outro).save("tests/test_outro.png")
    print("   💾 Guardado 'test/test_outro.png'")