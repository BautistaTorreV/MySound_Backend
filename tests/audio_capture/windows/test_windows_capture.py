# tests/audio_capture/windows/test_loopback_capture.py
import numpy as np
import soundfile as sf
import time
import threading

from audio_capture.capture import AudioCapture

OUTPUT_FILE = "test_loopback_audio.wav"
DURATION_SECONDS = 5  # Duración de la grabación

captured_frames = []

def audio_callback(indata, frames, time_info, status):
    """
    En pyaudiowpatch, 'indata' es un buffer de bytes con muestras de audio en formato int16 (por defecto).
    Convertimos a NumPy para luego concatenar en run_test().
    """
    if status:
        print(f"⚠️ Estado de captura: {status}")
    # Asumimos 2 canales (config["channels"] == 2), ajústalo si tu dispositivo difiere.
    arr = np.frombuffer(indata, dtype=np.int16).reshape(-1, 2)
    captured_frames.append(arr)

def run_test():
    print("🎙️ Test: Captura loopback desde dispositivo de salida por defecto (Windows)...")
    
    capture = AudioCapture(callback=audio_callback)
    config = capture.get_audio_config()

    if not config:
        print("❌ No se pudo obtener la configuración. Cancelando test.")
        return

    print(f"🔧 Configuración detectada: {config}")

    thread = threading.Thread(target=capture.start_capture)
    thread.daemon = True
    thread.start()

    print(f"⏱️ Grabando durante {DURATION_SECONDS} segundos...")
    time.sleep(DURATION_SECONDS)

    print("🛑 Finalizando grabación...")
    
    if not captured_frames:
        print("❌ No se capturó ningún audio.")
        return

    # Concatenar las porciones capturadas a forma [total_frames, 2]
    audio_data = np.concatenate(captured_frames, axis=0)
    sf.write(OUTPUT_FILE, audio_data, config["sample_rate"])
    print(f"✅ Audio guardado en: {OUTPUT_FILE}")

if __name__ == "__main__":
    run_test()


