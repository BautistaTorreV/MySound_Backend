import numpy as np
import scipy.signal as signal
import soundfile as sf
import time


NORMALIZATION_LEVEL = 0.8  # Nivel de normalización (ajustado entre 0.0 y 1.0)
FILTER_CUTOFF = 8000  # Filtro pasa-bajos para eliminar ruido de alta frecuencia (Hz)
FORMAT = "FLOAT32"  # Formato de audio estándar para WebRTC

class AudioProcessor:
    """Procesa el audio capturado antes de enviarlo a la transmisión en vivo."""

    def __init__(self, sample_rate=48000, channels=2, buffer_size=1024):
        """
        Inicializa el procesador de audio.

        :param sample_rate: Frecuencia de muestreo del audio (Hz).
        :param channels: Número de canales (1 = Mono, 2 = Estéreo).
        :param buffer_size: Tamaño del buffer de audio.
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.buffer_size = buffer_size
        self.prev_chunk = None  # Para evitar cortes bruscos entre buffers

    def normalize_audio(self, audio_data):
        """
        Normaliza el audio al nivel deseado sin distorsionarlo.

        :param audio_data: Array NumPy con el audio crudo capturado.
        :return: Audio normalizado.
        """
        max_val = np.max(np.abs(audio_data))
        if max_val > 0:
            audio_data = (audio_data / max_val) * NORMALIZATION_LEVEL
        return audio_data

    def apply_lowpass_filter(self, audio_data):
        """
        Aplica un filtro pasa-bajos para reducir ruido de alta frecuencia.

        :param audio_data: Array NumPy con el audio crudo capturado.
        :return: Audio filtrado.
        """
        nyquist = 0.5 * self.sample_rate
        normal_cutoff = FILTER_CUTOFF / nyquist
        b, a = signal.butter(2, normal_cutoff, btype="low", analog=False)
        return signal.lfilter(b, a, audio_data)

    def smooth_transitions(self, audio_data):
        """
        Suaviza transiciones entre buffers de audio para evitar saltos.

        :param audio_data: Array NumPy con el audio crudo capturado.
        :return: Audio con transiciones suavizadas.
        """
        if self.prev_chunk is not None:
            audio_data[:10] = (audio_data[:10] + self.prev_chunk[-10:]) / 2
        self.prev_chunk = audio_data
        return audio_data

    def process_audio(self, audio_data):
        """
        Aplica todos los procesos de mejora al audio.

        :param audio_data: Array NumPy con el audio crudo capturado.
        :return: Audio listo para ser enviado a la transmisión en vivo.
        """
        audio_data = self.normalize_audio(audio_data)
        audio_data = self.apply_lowpass_filter(audio_data)
        audio_data = self.smooth_transitions(audio_data)
        return audio_data


if __name__ == "__main__":
   

    input_audio, sample_rate = sf.read("test_audio.wav")
    
    
    processor = AudioProcessor(sample_rate=sample_rate)

   
    processed_audio = processor.process_audio(input_audio)

    
    sf.write("processed_audio.wav", processed_audio, sample_rate)
    print("✅ Archivo procesado guardado como 'processed_audio.wav'.")