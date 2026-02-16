from google import genai
import os

API_KEY = os.getenv("GEMINI_API_KEY")
API_KEY = "XXX" # <--- LA TUYA

try:
    client = genai.Client(api_key=API_KEY)
    print("🔍 Buscando modelos disponibles para tu llave...")
    
    # Listar modelos que sirven para generar contenido
    # Nota: La sintaxis de list_models varía, probamos lo estándar
    for m in client.models.list(config={"page_size": 100}):
        name = m.name.replace("models/", "")
        if "generateContent" in m.supported_generation_methods:
            if "flash" in name or "pro" in name:
                print(f"   ✅ Disponible: {name}")

except Exception as e:
    print(f"❌ Error: {e}")