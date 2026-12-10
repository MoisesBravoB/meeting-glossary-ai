# Meeting Glossary AI

Asistente flotante (*always-on-top*) para Windows que escucha el audio de tu PC (Zoom, Google Meet, Microsoft Teams, videos o charlas técnicas) mediante **WASAPI Loopback**, transcribe en tiempo real con **Groq Whisper** y muestra explicaciones claras de los términos técnicos mencionados, sin repetir conceptos ya explicados.

---

## Características principales

- **Captura directa del audio del sistema (WASAPI Loopback):** escucha cualquier reunión o video sin cables virtuales ni configuraciones extra.
- **Segmentación inteligente por voz (VAD):** detecta silencios y recorta segmentos de voz automáticamente antes de transcribir.
- **Transcripción en tiempo real con Groq Whisper:** usa `whisper-large-v3-turbo` con filtrado de alucinaciones comunes.
- **Glosario técnico con memoria de reunión:** identifica términos relevantes, los agrupa por categoría y evita repetir los ya explicados.
- **Explicación ampliada bajo demanda:** permite profundizar en cualquier término detectado con un clic.
- **Interfaz flotante minimalista tipo iPhone:** ventana oscura *always-on-top* con fuentes Segoe UI Variable/Inter, opacidad ajustable, buscador en vivo, medidor de nivel de audio y botones estilo píldora.
- **Instalador nativo para Windows:** disponible como `.exe` en GitHub Releases sin necesidad de instalar Python.

---

## Descarga e instalación (Windows — recomendado)

1. Descarga el instalador `MeetingGlossaryAI-Setup-1.1.0.exe` desde la página de [Releases](https://github.com/MoisesBravoB/meeting-glossary-ai/releases/latest).
2. Ejecuta el instalador y sigue el asistente (no requiere instalar Python).
3. Abre **Meeting Glossary AI**, entra en **⚙ Ajustes** y pega tu **Groq API Key** gratuita desde [console.groq.com/keys](https://console.groq.com/keys).

> En la versión instalada, tu configuración se guarda automáticamente en `%APPDATA%\MeetingGlossaryAI\config.json` para conservar tus ajustes entre actualizaciones.

---

## Uso rápido

1. Haz clic en **⚙ Ajustes** y configura tu **Groq API Key** (en modo código fuente también puedes usar un archivo `.env` basado en `.env.example`).
2. Deja el dispositivo de audio en **Salida predeterminada de Windows (automático)** o selecciona tus audífonos/altavoces específicos.
3. Haz clic en **▶ Escuchar** mientras estás en una reunión o viendo una charla técnica.
4. Verifica que la barra verde de nivel de audio se mueva cuando alguien habla.

### Consejos de uso

- **Audífonos Bluetooth sin señal:** abre **⚙ Ajustes**, pulsa `↻` y selecciona explícitamente tus audífonos en *Audio del sistema*.
- **Volumen bajo en reuniones:** reduce el *Umbral de voz (VAD)* en Ajustes (por ejemplo, de `0.012` a `0.006`).
- **Ahorro de cuota gratuita de Groq:** usa `openai/gpt-oss-20b` (por defecto, muy rápido). Si prefieres explicaciones más extensas, puedes cambiar a `openai/gpt-oss-120b` en Ajustes.

---

## Desarrollo desde código fuente

### Requisitos
- **Windows 10 / 11 (64-bit)**
- **Python 3.10, 3.11 o 3.12**
- Una API Key gratuita de Groq: [console.groq.com/keys](https://console.groq.com/keys)

### Instalación y ejecución (PowerShell)

```powershell
git clone https://github.com/MoisesBravoB/meeting-glossary-ai.git
cd meeting-glossary-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

También puedes iniciar la app directamente con `run.bat`.

**Nota:** la interfaz ha sido rediseñada con un estilo minimalista tipo iPhone (fuentes Segoe UI Variable/Inter, tema oscuro, botones estilo píldora y diálogos de ajustes renovados).

### Pruebas unitarias

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Compilación de ejecutable e instalador

- **Solo ejecutable portable (`.exe`):**
  ```bat
  build_exe.bat
  ```
  Genera `dist\MeetingGlossaryAI.exe` con PyInstaller y crea un acceso directo en el Escritorio.

- **Instalador completo de Windows (PyInstaller + Inno Setup 6):**
  Requiere [Inno Setup 6](https://jrsoftware.org/isinfo.php) instalado.
  ```bat
  build_installer.bat 1.0.0
  ```
  Genera `installer\output\MeetingGlossaryAI-Setup-1.0.0.exe` listo para publicar en GitHub Releases.

---

## Estructura del proyecto

```text
meeting-glossary-ai/
├── main.py                        # Punto de entrada de la app Qt
├── config.py                      # Carga y persistencia de configuración (%APPDATA% / local)
├── pipeline.py                    # Orquestación audio -> VAD -> Whisper -> LLM -> UI
├── audio/
│   ├── capture.py                 # Captura WASAPI Loopback y remuestreo a 16 kHz mono
│   └── vad_segmenter.py           # Detector de actividad de voz (VAD) y empaquetado WAV
├── ai/
│   ├── transcriber.py             # Cliente Groq Whisper y filtro de alucinaciones
│   ├── explainer.py               # Extracción y explicación de términos técnicos con Groq
│   └── memory.py                  # Memoria de contexto y deduplicación de términos
├── ui/
│   ├── overlay.py                 # Ventana flotante principal
│   └── widgets.py                 # Tarjetas de términos, barra de audio y diálogo de ajustes
├── installer/
│   └── MeetingGlossaryAI.iss      # Script de Inno Setup 6
├── tests/
│   └── test_core.py               # Pruebas unitarias de audio, VAD, memoria e IA
├── build_exe.bat                  # Script para compilar ejecutable con PyInstaller
└── build_installer.bat            # Script para compilar ejecutable + instalador Windows
```
