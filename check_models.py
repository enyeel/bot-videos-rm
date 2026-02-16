from dotenv import load_dotenv
load_dotenv()

from google import genai
import os

API_KEY = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=API_KEY)
    print("🔍 Buscando modelos disponibles para tu llave...")
    
    # Listar modelos disponibles y mostrar sus atributos principales
    for m in client.models.list(config={"page_size": 100}):
        name = getattr(m, "name", "desconocido").replace("models/", "")
        print(f"\nModelo: {name}")
        # Mostrar los atributos principales del modelo
        for attr in ["description", "version", "display_name", "input_token_limit", "output_token_limit"]:
            value = getattr(m, attr, None)
            if value:
                print(f"   {attr}: {value}")
        # Si quieres ver todos los atributos disponibles, descomenta la siguiente línea:
        # print(vars(m))

except Exception as e:
    print(f"❌ Error: {e}")