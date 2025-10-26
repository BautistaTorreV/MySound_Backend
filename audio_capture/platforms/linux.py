import subprocess
import sounddevice as sd
import numpy as np
import sys
import time

# 📌 Parámetros globales
DEFAULT_SAMPLE_RATE = 48000  # 48kHz - Estándar para streaming
DEFAULT_CHANNELS = 2  # Estéreo
DEFAULT_BUFFER_SIZE = 1024  # Baja latencia

def install_and_start_audio_service():
    """ Asegura que PipeWire o PulseAudio estén instalados y corriendo. """
    try:
        # 🔍 Primero intentamos detectar si ya están disponibles
        if is_pipewire_running() or is_pulseaudio_running():
            return  # Ya está en ejecución

        print("⚠️ No se detectó un servidor de audio activo. Intentando instalar...")

        # 🛠 Instalar PipeWire o PulseAudio si no están instalados
        subprocess.run(["sudo", "apt-get", "update"], check=True)
        subprocess.run(["sudo", "apt-get", "install", "-y", "pipewire", "pulseaudio"], check=True)

        # 🔄 Intentar iniciar PipeWire y PulseAudio
        subprocess.run(["systemctl", "--user", "enable", "pipewire"], check=True)
        subprocess.run(["systemctl", "--user", "start", "pipewire"], check=True)
        subprocess.run(["pulseaudio", "--start"], check=True)

        time.sleep(2)  # Esperar a que los servicios se inicien correctamente

        if is_pipewire_running() or is_pulseaudio_running():
            print("✅ PipeWire/PulseAudio instalados y en ejecución.")
        else:
            print("❌ No se pudo iniciar PipeWire/PulseAudio. Requiere revisión manual.")
            sys.exit(1)

    except Exception as e:
        print(f"⚠️ Error al instalar o iniciar PipeWire/PulseAudio: {e}")
        sys.exit(1)

def is_pulseaudio_running():
    """ Verifica si PulseAudio está activo en el sistema. """
    try:
        subprocess.run(["pulseaudio", "--check"], check=True)
        return True
    except subprocess.CalledProcessError:
        return False
    except FileNotFoundError:
        return False

def is_pipewire_running():
    """ Verifica si PipeWire está activo en el sistema. """
    try:
        result = subprocess.run(["systemctl", "--user", "is-active", "pipewire"], capture_output=True, text=True)
        return result.stdout.strip() == "active"
    except Exception:
        return False

def get_audio_sink():
    """ Obtiene la salida de audio actual y configura un monitor de audio en Pulseaudio/PipeWire. """
    try:
        # 🔄 Instalar y arrancar PipeWire/PulseAudio si no están en ejecución
        install_and_start_audio_service()

        # Detecta si se usa PipeWire o PulseAudio
        if is_pipewire_running():
            print("✅ PipeWire detectado. Configurando captura de audio...")
            command = ["pactl", "list", "sinks"]
        elif is_pulseaudio_running():
            print("✅ PulseAudio detectado. Configurando captura de audio...")
            command = ["pacmd", "list-sinks"]
        else:
            print("❌ No se detectó un servidor de audio compatible.")
            sys.exit(1)

        # Ejecutar comando para obtener dispositivos de salida
        result = subprocess.run(command, capture_output=True, text=True)
        sinks = result.stdout.split("\n")

        # Buscar la línea con el dispositivo activo
        active_sink = None
        for i, line in enumerate(sinks):
            if "* index:" in line or "RUNNING" in line:
                active_sink = sinks[i].strip().split()[-1]
                break

        if not active_sink:
            print("❌ No se pudo detectar la salida de audio activa.")
            sys.exit(1)

        # Crear un monitor para capturar el audio sin afectar la salida
        monitor_name = f"{active_sink}.monitor"
        print(f"🔊 Usando monitor de audio: {monitor_name}")
        return monitor_name

    except Exception as e:
        print(f"⚠️ Error al obtener la salida de audio: {e}")
        sys.exit(1)

def capture_audio(callback):
    """ Captura el audio del sistema en tiempo real usando PulseAudio/PipeWire. """
    
    # 🔍 Obtener la salida de audio actual
    output_monitor = get_audio_sink()

    print("🎙️ Iniciando captura de audio...")
    try:
        with sd.InputStream(device=output_monitor,
                            channels=DEFAULT_CHANNELS,
                            samplerate=DEFAULT_SAMPLE_RATE,
                            callback=callback,
                            blocksize=DEFAULT_BUFFER_SIZE):
            print("🔴 Capturando audio en tiempo real... (presiona Ctrl+C para detener)")
            while True:
                sd.sleep(1000)
    except Exception as e:
        print(f"❌ Error en la captura de audio: {e}")

def get_audio_config():
    """ Retorna la configuración de audio en Linux. """
    return {
        "device": get_audio_sink(),
        "sample_rate": DEFAULT_SAMPLE_RATE,
        "channels": DEFAULT_CHANNELS,
        "buffer_size": DEFAULT_BUFFER_SIZE,
    }

# 📌 Prueba: Imprime la configuración detectada
if __name__ == "__main__":
    config = get_audio_config()
    print("🔊 Configuración de audio en Linux:", config)

    # Función de prueba para recibir los datos de audio
    def audio_callback(indata, frames, time, status):
        if status:
            print(f"⚠️ Error de audio: {status}")
        audio_data = np.frombuffer(indata, dtype=np.float32)
        print(f"🎵 Audio capturado: {len(audio_data)} muestras")

    capture_audio(audio_callback)