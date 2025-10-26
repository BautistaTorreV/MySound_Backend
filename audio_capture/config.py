import sys
import importlib

# Parámetros globales de audio
DEFAULT_SAMPLE_RATE = 48000  # 48kHz - estándar para transmisión en vivo
DEFAULT_CHANNELS = 2          # Estéreo
DEFAULT_BUFFER_SIZE = 1024    # Tamaño del buffer (ajustable según latencia)

# Mapeo de plataformas a rutas de módulo
PLATFORM_MAP = {
    "darwin": "audio_capture.platforms.macos.macos",
    "win32": "audio_capture.platforms.windows.windows_capture",
    "linux": "audio_capture.platforms.linux",
}

def get_audio_config():
    """
    Retorna la configuración del sistema de audio según el sistema operativo.
    """
    platform_key = sys.platform
    for key in PLATFORM_MAP:
        if platform_key.startswith(key):
            platform_module = importlib.import_module(PLATFORM_MAP[key])
            break
    else:
        raise NotImplementedError("❌ Sistema operativo no soportado.")

    config = platform_module.get_audio_config()

    # Agregar parámetros estándar
    config.update({
        "sample_rate": DEFAULT_SAMPLE_RATE,
        "channels": DEFAULT_CHANNELS,
        "buffer_size": DEFAULT_BUFFER_SIZE,
    })

    return config

# Prueba: imprime la configuración detectada
if __name__ == "__main__":
    config = get_audio_config()
    print("🔊 Configuración de audio detectada:", config)
