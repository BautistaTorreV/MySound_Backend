import pytest
import sys
import asyncio
import websockets
import json
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from audio_capture.capture import AudioCapture
from audio_capture.config import get_audio_config
from audio_capture.sender import AudioSender
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
# 📌 Marcar pruebas según sistema operativo
def pytest_configure(config):
    config.addinivalue_line("markers", "macos: Tests para macOS")
    config.addinivalue_line("markers", "windows: Tests para Windows")
    config.addinivalue_line("markers", "linux: Tests para Linux")

# 📌 Fixture para detectar el sistema operativo
@pytest.fixture(scope="session")
def os_platform():
    """ Devuelve el sistema operativo en el que se ejecutan los tests. """
    if sys.platform == "darwin":
        return "macos"
    elif sys.platform.startswith("win"):
        return "windows"
    elif sys.platform.startswith("linux"):
        return "linux"
    else:
        pytest.fail("❌ Plataforma no soportada.")

# 📌 Fixture para obtener la configuración de audio
@pytest.fixture(scope="session")
def audio_config(os_platform):
    """ Devuelve la configuración de audio según el sistema operativo. """
    config = get_audio_config()
    assert "device_index" in config or "device" in config, "❌ No se detectó un dispositivo de salida válido."
    print(f"🎧 Configuración de audio detectada en {os_platform}: {config}")
    return config

# 📌 Fixture para inicializar la captura de audio
@pytest.fixture(scope="function")
def audio_capture():
    """ Devuelve una instancia de AudioCapture lista para usar. """
    def audio_callback(indata, frames, time, status):
        if status:
            print(f"⚠️ Error de audio detectado: {status}")
        else:
            print(f"🎵 Audio capturado: {len(indata)} muestras")

    capture = AudioCapture(callback=audio_callback)
    return capture

# 📌 Fixture para configurar el WebSocket de WebRTC de prueba
@pytest.fixture(scope="function")
async def mock_webrtc_server():
    """ Simula un WebSocket de WebRTC para pruebas sin servidor real. """
    async def websocket_handler(websocket, path):
        async for message in websocket:
            data = json.loads(message)
            if data["type"] == "audio_stream":
                response = json.dumps({"type": "audio_chunk", "username": data["username"]})
                await websocket.send(response)

    server = await websockets.serve(websocket_handler, "localhost", 8765)
    yield server
    server.close()
    await server.wait_closed()

# 📌 Fixture para inicializar el envío de audio
@pytest.fixture(scope="function")
async def audio_sender(audio_config, mock_webrtc_server):
    """ Devuelve una instancia de AudioSender lista para transmitir audio. """
    sender = AudioSender(stream_id="test-stream", username="test-user")
    return sender