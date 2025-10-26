# sender.py
import asyncio
import json
import websockets
import numpy as np
import sys
from aiortc import MediaStreamTrack
import numpy as np
import asyncio
import av
from aiortc import RTCPeerConnection, RTCSessionDescription
from audio_capture.capture import AudioCapture
from audio_capture.processor import AudioProcessor






class AudioCaptureTrack(MediaStreamTrack):
    kind = "audio"

    def __init__(self, sample_rate=48000, channels=2):
        super().__init__()  # tipo audio
        self.queue = asyncio.Queue()
        self.sample_rate = sample_rate
        self.channels = channels

    def add_audio_chunk(self, audio_chunk: np.ndarray):
        self.queue.put_nowait(audio_chunk)

    async def recv(self):
        audio = await self.queue.get()
        frame = av.AudioFrame.from_ndarray(audio, format="flt", layout="stereo" if self.channels == 2 else "mono")
        frame.sample_rate = self.sample_rate
        return frame


class WebRTCSender:
    def __init__(self, signaling_url):
        self.signaling_url = signaling_url
        self.pc = RTCPeerConnection()

        # 🎙️ Track personalizado
        self.audio_track = AudioCaptureTrack()
        self.pc.addTrack(self.audio_track)

        # 🎛 Procesador
        self.processor = AudioProcessor()

    def audio_callback(self, indata, frames, time_info, status):
        audio_data = np.frombuffer(indata, dtype=np.float32)
        processed = self.processor.process_audio(audio_data)
        self.audio_track.add_audio_chunk(processed)

    async def run(self):
        async with websockets.connect(self.signaling_url) as ws:
            offer = await self.pc.createOffer()
            await self.pc.setLocalDescription(offer)
            await ws.send(json.dumps({
                "type": "offer",
                "sdp": offer.sdp,
                "type_sdp": offer.type
            }))

            while True:
                response = json.loads(await ws.recv())
                if response["type"] == "answer":
                    answer = RTCSessionDescription(sdp=response["sdp"], type=response["type_sdp"])
                    await self.pc.setRemoteDescription(answer)

    def start(self):
        # 🔊 Iniciar captura de audio del sistema
        capturer = AudioCapture(callback=self.audio_callback)
        print("🔊 Configuración de audio detectada:", capturer.get_audio_config())

        # 🧵 Lanzar captura en hilo separado
        loop = asyncio.get_event_loop()
        loop.run_in_executor(None, capturer.start_capture)

        # 🚀 Lanzar negociación WebRTC
        loop.run_until_complete(self.run())


class AudioSender:
    def __init__(self, stream_id, username):
        self.stream_id = stream_id
        self.username = username
        # Puedes agregar más inicialización aquí según lo que necesiten tus tests


if __name__ == "__main__":
    stream_id = "uuid-del-stream"
    sender = WebRTCSender(f"ws://localhost:8000/ws/webrtc/signaling/{stream_id}/")
    sender.start()