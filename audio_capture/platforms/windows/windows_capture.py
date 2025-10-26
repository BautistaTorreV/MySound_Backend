# windows_capture.py
import time
import wave
import numpy as np

import pyaudiowpatch as pyaudio

# Parámetros por defecto
DEFAULT_SAMPLE_RATE = 48000  # 48kHz
DEFAULT_CHANNELS = 2
DEFAULT_BUFFER_SIZE = 1024   # Tamaño de bloque

def get_audio_config():
    """
    Retorna una configuración básica de audio.
    En pyaudiowpatch, obtendremos realmente la config al abrir el stream.
    """
    return {
        "sample_rate": DEFAULT_SAMPLE_RATE,
        "channels": DEFAULT_CHANNELS,
        "buffer_size": DEFAULT_BUFFER_SIZE
    }

def capture_audio(callback):
    """
    Captura audio en modo loopback (lo que suena en los altavoces) utilizando pyaudiowpatch + WASAPI.
    Llama a 'callback' cada vez que se obtenga un bloque de audio.
    """
    config = get_audio_config()
    if not config:
        print("❌ No se pudo obtener la configuración de audio. Cancelando captura.")
        return

    sample_rate = config["sample_rate"]
    channels = config["channels"]
    blocksize = config["buffer_size"]

    print("🎙️ Iniciando captura WASAPI loopback con pyaudiowpatch...")

    # Inicializar PyAudio
    p = pyaudio.PyAudio()
    try:
        # Obtener info del host API WASAPI
        wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
        # Por defecto, 'defaultOutputDevice' es el índice del dispositivo de salida
        output_device_index = wasapi_info["defaultOutputDevice"]
        default_speakers = p.get_device_info_by_index(output_device_index)

        # Si no es un loopback device, buscar uno con nombre parecido y "isLoopbackDevice"
        if not default_speakers.get("isLoopbackDevice", False):
            loopback_candidate = None
            for i in range(p.get_device_count()):
                dev_info = p.get_device_info_by_index(i)
                # Buscar un dispositivo que sea loopback y cuyo nombre contenga el del default
                if dev_info.get("isLoopbackDevice") and default_speakers["name"] in dev_info["name"]:
                    loopback_candidate = dev_info
                    break

            if loopback_candidate is None:
                print("❌ No se encontró dispositivo loopback para los altavoces predeterminados.")
                p.terminate()
                return
            else:
                default_speakers = loopback_candidate

        device_index = default_speakers["index"]
        device_name = default_speakers["name"]
        sr = int(default_speakers["defaultSampleRate"])
        max_channels = default_speakers["maxInputChannels"]

        # Ajustar canales a lo soportado por el dispositivo
        channels = min(channels, max_channels)
        print(f"🎙️ Capturando en loopback desde: ({device_index}) {device_name}")
        print(f"   Sample Rate = {sr}, Channels = {channels}, Chunk = {blocksize}")

        def py_audio_callback(in_data, frame_count, time_info, status_flags):
            """
            Callback de PyAudio: se llama por cada bloque de audio capturado.
            'in_data' es bytes, la pasamos tal cual al 'callback' del usuario en la forma esperada.
            """
            # Convertir el raw bytes a np.float32, si deseas procesarlo como array
            # Sin embargo, en tu callback original esperas algo tipo (data, frames, time_info, status).
            # Reproducimos la firma original:
            callback(in_data, frame_count, time_info, status_flags)
            return (None, pyaudio.paContinue)

        # Abrir stream en loopback
        stream = p.open(
            format=pyaudio.paInt16,      # 16 bits
            channels=channels,
            rate=sr,
            frames_per_buffer=blocksize,
            input=True,
            input_device_index=device_index,
            stream_callback=py_audio_callback
        )

        # Inicia la captura
        stream.start_stream()
        print("🎙️ Capturando audio loopback... (Ctrl+C para detener)")

        # Mantener el script corriendo mientras se captura
        try:
            while stream.is_active():
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n🛑 Captura interrumpida por el usuario.")

        # Cerrar stream
        stream.stop_stream()
        stream.close()

    except Exception as e:
        print(f"❌ Error durante la captura de audio loopback: {e}")
    finally:
        p.terminate()







