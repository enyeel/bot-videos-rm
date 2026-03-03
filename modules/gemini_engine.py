from dotenv import load_dotenv
load_dotenv()

import os
import random
from google import genai
from google.genai import types

# --- CONFIGURACIÓN ---
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Configurar Cliente Gemini
client = None
HAY_GEMINI = False

if API_KEY and API_KEY != "TU_API_KEY_REAL_AQUI":
    try:
        client = genai.Client(api_key=API_KEY)
        HAY_GEMINI = True
        print("✅ Motor Gemini: CONECTADO y LISTO.")
    except Exception as e:
        print(f"⚠️ Error conectando Gemini: {e}")
else:
    print("⚠️ Gemini: No hay API Key configurada. Usando modo RESPALDO.")

# --- GUIONES DE RESPALDO ---
BACKUP_SCRIPTS = [
    "¡Atención! Llegó la nave que esperabas: {car}. Motor al cien y papeles en regla. Precio: {price}. ¡Manda mensaje y gánalo!",
    "¿Buscas {car}? Lo tenemos en Rodriguez Motors. Potencia y seguridad por solo {price}. Aceptamos cambio. ¡Ven a verlo!",
    "¡Joyita recién llegada! {car} impecable. Listo para carretera. Llévatelo hoy por {price}. ¡Crédito disponible!"
]

def generar_guion_venta(car_name, price, features, tone="agresivo", max_palabras=50):
    print(f"🧠 Gemini: Escribiendo guion para {car_name}...")
    
    if HAY_GEMINI and client:
        try:
            prompt = f"""
            Eres un vendedor de autos experto en México.
            Escribe un guion para TikTok (video corto) vendiendo un {car_name}.
            
            Datos:
            - Precio: {price}
            - Features: {features}
            
            Tono: {tone} (Usa palabras como 'nave', 'joya', 'oportunidad').
            Longitud: Exactamente {max_palabras} palabras (ni más, ni menos).
            Formato: Texto plano, sin emojis, sin hashtags, sin títulos.
            """
            
            response = client.models.generate_content(
                model=MODEL_NAME, # O usa "gemini-1.5-flash" si prefieres
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            print(f"❌ Error al generar con Gemini: {e}")
            # Si falla, caemos al return de abajo (respaldo)
    
    # Fallback
    print("⚠️ Usando guion de respaldo (La IA no respondió).")
    script_base = random.choice(BACKUP_SCRIPTS)
    return script_base.format(car=car_name, price=price)

def obtener_features_ia(car_name):
    print(f"🕵️‍♂️ Gemini: Investigando specs del {car_name}...")
    
    if HAY_GEMINI and client:
        try:
            prompt = f"""
            Dime 3 características técnicas atractivas del auto: "{car_name}".
            Formato: Solo las 3 características separadas por comas. Nada más.
            Ejemplo: Motor Turbo, Piel, Quemacocos
            """
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            print(f"❌ Error investigando features: {e}")

    return "Motor excelente, Interiores cuidados, Papeles en orden"

# --- 🧪 TEST UNITARIO ---
if __name__ == "__main__":
    print("🧪 PROBANDO GEMINI ENGINE V2...")
    # Prueba rápida
    carro = "Silveraado 2020"
    precio = "$450,000"
    guion = generar_guion_venta(carro, precio, obtener_features_ia(carro))
    print(f"\n📜 Resultado:\n{guion}")