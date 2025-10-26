import time
import threading
import numpy as np
import soundfile as sf
from audio_capture.capture import AudioCapture

# Lista global para almacenar los bloques de audio capturados
captured_audio = []

def audio_callback(indata, frames, time_info, status):
    """
    Callback de prueba para la captura de audio:
    Imprime la forma (frames, channels) de los datos recibidos y los guarda en una lista.
    """
    if status:
        print(f"⚠️ Estado de audio: {status}")
    try:
        # 'indata' ya es un arreglo de NumPy (frames, channels), tipo float32
        audio_data = indata.copy()
        print(f"🎵 Capturado: {audio_data.shape} (frames, channels)")
        captured_audio.append(audio_data)
    except Exception as e:
        print(f"❌ Error procesando audio: {e}")

def test_get_audio_config():
    """
    Prueba la obtención de la configuración de audio.
    """
    print("== Probando get_audio_config() ==")
    capture = AudioCapture(callback=audio_callback)
    config = capture.get_audio_config()
    if config:
        print("✅ Configuración de audio obtenida:")
        for k, v in config.items():
            print(f"  {k}: {v}")
    else:
        print("❌ Error: No se obtuvo la configuración de audio.")

def test_capture_audio():
    """
    Prueba la captura de audio iniciando el stream por 5 segundos y guarda el resultado en un archivo WAV.
    """
    global captured_audio
    print("\n== Probando capture_audio() ==")
    capture = AudioCapture(callback=audio_callback)
    
    # Función para iniciar la captura
    def run_capture():
        capture.start_capture()

    capture_thread = threading.Thread(target=run_capture, daemon=True)
    capture_thread.start()

    print("⏱️ Capturando audio durante 5 segundos...")
    time.sleep(5)
    print("🛑 Finalizando prueba de captura (usa Ctrl+C si es necesario).")
    
    # Concatenamos los bloques capturados en un solo array
    if captured_audio:
        # Unimos por la primera dimensión (frames)
        audio_array = np.concatenate(captured_audio, axis=0)

        # Obtenemos la configuración para usar el sample_rate
        config = capture.get_audio_config()
        sample_rate = int(config["sample_rate"])

        # Guardamos el audio en un archivo WAV
        sf.write("captured_audio.wav", audio_array, sample_rate)
        print("✅ Audio guardado en 'captured_audio.wav'")
    else:
        print("❌ No se capturó audio.")

if __name__ == "__main__":
    test_get_audio_config()
    test_capture_audio()