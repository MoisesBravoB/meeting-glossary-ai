# Meeting Glossary AI (Windows — Python todo-en-uno)

Asistente flotante (*always-on-top*) para Windows que escucha todo el audio de tu PC (Zoom, Meet, Teams, videos) mediante **WASAPI Loopback**, transcribe en tiempo real con **Groq Whisper** y muestra explicaciones claras de los términos técnicos que se mencionan, sin repetir conceptos ya explicados.

## Requisitos
- **Windows 10 / 11**
- **Python 3.10, 3.11 o 3.12**
- Una API Key gratuita de Groq: [console.groq.com/keys](https://console.groq.com/keys)

## Descarga e instalación (Windows)

Descarga el instalador `MeetingGlossaryAI-Setup-1.0.0.exe` desde la sección de [Releases](https://github.com/MoisesBravoB/meeting-glossary-ai/releases) y ejecútalo. No requiere instalar Python.

## Instalación desde código fuente (PowerShell)

```powershell
cd meeting-glossary-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecución

```powershell
python main.py
```

1. Haz clic en **⚙ Ajustes** y pega tu **Groq API Key** (también puedes ponerla en un archivo `.env` como `GROQ_API_KEY=gsk_...`).
2. Deja el dispositivo de audio en **Salida predeterminada de Windows (automático)** o elige tus audífonos/altavoces específicos.
3. Haz clic en **▶ Escuchar** mientras estás en Zoom o viendo una charla técnica.
4. Verifica que la barra verde de nivel de audio se mueva cuando alguien habla.

## Consejos de uso
- **Si usas audífonos Bluetooth y no detecta audio:** abre **⚙ Ajustes**, pulsa `↻` y selecciona explícitamente tus audífonos en *Audio del sistema*.
- **Si el volumen de Zoom es bajo:** reduce el *Umbral de voz (VAD)* en Ajustes (por ejemplo, de `0.012` a `0.006`).
- **Ahorro de cuota gratuita de Groq:** usa `openai/gpt-oss-20b` (por defecto, ultra rápido). Si quieres explicaciones más detalladas, puedes cambiar a `openai/gpt-oss-120b` en Ajustes.
