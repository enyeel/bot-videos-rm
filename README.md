# 🚗 Rodriguez Motors AI Studio: Automated Video Pipeline
Un motor de generación de contenido publicitario que reduce el tiempo de edición de 40 minutos a 5 minutos por video.

## 🎯 El Problema
Los lotes de autos necesitan contenido constante para TikTok/Reels, pero la edición manual es lenta (40 min/video) y propensa a errores. Este sistema automatiza la creación de videos promocionales de alta fidelidad.

## 🛠️ Arquitectura y Stack
- **Orquestador (Python):** Gestiona el flujo de datos desde Google Sheets y Drive hacia el renderizador.
- **Brain (Gemini AI):** Genera guiones persuasivos adaptados a la duración exacta del clip y extrae specs técnicas del vehículo.
- **Visual Engine (Pillow):** Procesamiento dinámico de imágenes con fondos desenfocados, esquinas redondeadas y tipografía neón multilínea.
- **Audio Engine (Edge-TTS):** Síntesis de voz con sincronización de "Outro" solapado para un cierre profesional.
- **Video Assembler (MoviePy):** Renderizado con transiciones crossfade y mezclas de audio multicanal.

## 🚀 Key Features (Lo que me hace diferente)
- **Smart Local Caching:** Sistema de sincronización que copia fotos de Google Drive a disco local para eliminar latencia de red durante el renderizado.
- **Interactive CLI:** Interfaz amigable con questionary para que cualquier persona pueda operar el bot sin tocar el código.
- **Fallback Logic:** Si la IA falla, el sistema tiene guiones de respaldo para asegurar que el negocio nunca se detenga.
