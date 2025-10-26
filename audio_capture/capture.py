import sys
import numpy as np
import importlib

DEFAULT_SAMPLE_RATE = 48000  # 48kHz
DEFAULT_CHANNELS = 2         # Estéreo
DEFAULT_BUFFER_SIZE = 1024   # Baja latencia

# Variable global para cachear el módulo de plataforma detectado
_platform_module = None

PLATFORM_MAP = {
    "darwin": "audio_capture.platforms.macos.macos",
    "win32": "audio_capture.platforms.windows.windows_capture",
    "linux": "audio_capture.platforms.linux",
}

def detect_platform():
    global _platform_module
    if _platform_module is None:
        platform_key = sys.platform
        for key in PLATFORM_MAP:
            if platform_key.startswith(key):
                print(f"✅ Plataforma detectada: {key}. Cargando módulo correspondiente...")
                _platform_module = importlib.import_module(PLATFORM_MAP[key])
                break
        if _platform_module is None:
            raise NotImplementedError("❌ Plataforma no soportada.")
    return _platform_module

class AudioCapture:
    """ Módulo universal para capturar audio del sistema. """

    def __init__(self, callback):
        """
        Inicializa la captura de audio y asigna el módulo de la plataforma.
        """
        self.callback = callback
        self.platform_module = detect_platform()

    def start_capture(self):
        """ Inicia la captura de audio en la plataforma correspondiente. """
        if self.platform_module:
            print("🎙️ Iniciando captura de audio en tiempo real...")
            self.platform_module.capture_audio(self.callback)
        else:
            print("❌ Error: No se pudo iniciar la captura de audio.")

    def get_audio_config(self):
        """ Obtiene la configuración de audio para la plataforma actual. """
        if self.platform_module:
            return self.platform_module.get_audio_config()
        else:
            return {}

if __name__ == "__main__":
    def audio_callback(indata, frames, time_info, status):
        if status:
            print(f"⚠️ Error de audio: {status}")
        audio_data = np.frombuffer(indata, dtype=np.float32)
        print(f"🎵 Audio capturado: {len(audio_data)} muestras")

    capture = AudioCapture(callback=audio_callback)
    print("🔊 Configuración de audio detectada:", capture.get_audio_config())
    capture.start_capture()
