import os
import ctypes
import ctypes.util
import time
import sounddevice as sd
import numpy as np

# ==========================
# 1) Estructura y configuración nativa
# ==========================

class MacOSAudioConfig(ctypes.Structure):
    _fields_ = [
        ("sampleRate", ctypes.c_double),    # Frecuencia de muestreo
        ("channels", ctypes.c_int),           # Número de canales (ej. 2 para estéreo)
        ("deviceIndex", ctypes.c_int),        # Índice del dispositivo (para libs como sounddevice)
        ("deviceUID", ctypes.c_char * 256)      # UID del dispositivo (cadena de 256 bytes)
    ]

lib_path = os.path.join(os.path.dirname(__file__), "libmacos.dylib")
try:
    lib = ctypes.CDLL(lib_path)
except OSError as e:
    raise RuntimeError(f"No se pudo cargar la librería macos: {e}")

lib.setupMacOSAudio.argtypes = []
lib.setupMacOSAudio.restype = MacOSAudioConfig

# getDeviceUIDByName exportada
lib.getDeviceUIDByName.argtypes = [ctypes.c_void_p]
lib.getDeviceUIDByName.restype = ctypes.c_void_p

# getSubDeviceFromAggregate: recibe un CFStringRef para BlackHoleUID y devuelve un AudioDeviceID
lib.getSubDeviceFromAggregate.argtypes = [ctypes.c_void_p]
lib.getSubDeviceFromAggregate.restype = ctypes.c_uint32

# SetDeviceVolume: recibe un AudioDeviceID y un volumen (c_float), retorna OSStatus
lib.SetDeviceVolume.argtypes = [ctypes.c_uint32, ctypes.c_float]
lib.SetDeviceVolume.restype = ctypes.c_int

_audio_config = None

def get_audio_config():
    """
    Llama a setupMacOSAudio() y devuelve la configuración en forma de diccionario.
    Se cachea el resultado para evitar ejecuciones repetidas.
    """
    global _audio_config
    if _audio_config is None:
        _audio_config = lib.setupMacOSAudio()
    return {
        "sample_rate": _audio_config.sampleRate,
        "channels": _audio_config.channels,
        "device_index": _audio_config.deviceIndex,
        "device_uid": _audio_config.deviceUID.decode("utf-8").rstrip("\x00")
    }

DEFAULT_BLOCKSIZE = 1024  # Fijamos el blocksize para tener ~47 callbacks/segundo a 48kHz

# ==========================
# 2) Funciones para detectar BlackHole
# ==========================

def get_blackhole_uid():
    """
    Usa getDeviceUIDByName para obtener el UID de "BlackHole 2ch".
    Ajusta el nombre según tu sistema.
    """
    cf = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))
    cf.CFStringCreateWithCString.restype = ctypes.c_void_p
    cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
    kCFAllocatorDefault = ctypes.c_void_p.in_dll(cf, "kCFAllocatorDefault")
    kCFStringEncodingUTF8 = 0x08000100

    blackhole_name = b"BlackHole 2ch"
    bh_name = cf.CFStringCreateWithCString(kCFAllocatorDefault, blackhole_name, kCFStringEncodingUTF8)
    result = lib.getDeviceUIDByName(bh_name)
    if not result:
        return None
    buffer = ctypes.create_string_buffer(256)
    cf.CFStringGetCString.restype = ctypes.c_bool
    cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_uint32]
    success = cf.CFStringGetCString(result, buffer, 256, kCFStringEncodingUTF8)
    if not success:
        return None
    return buffer.value.decode("utf-8")

def find_blackhole_input_index():
    """
    Busca en sd.query_devices() el índice de un dispositivo de entrada que contenga "BlackHole".
    """
    bh_uid = get_blackhole_uid()
    if not bh_uid:
        print("❌ No se encontró el UID de BlackHole 2ch.")
        return None
    print(f"✅ UID obtenido de BlackHole 2ch: {bh_uid}")

    devices = sd.query_devices()
    for i, dev in enumerate(devices):
        if "BlackHole" in dev["name"] and dev["max_input_channels"] > 0:
            print(f"✅ Se encontró BlackHole 2ch como dispositivo de entrada: {dev['name']} (Index: {i})")
            return i
    print("❌ No se encontró BlackHole 2ch como dispositivo de entrada.")
    return None

# ==========================
# 3) Función para cambiar el volumen local
# ==========================

def change_local_volume(desired_volume):
    """
    Recibe un valor de volumen (0.0 a 1.0) desde la interfaz y ajusta el volumen del 
    subdispositivo real (el que no es BlackHole) usando las funciones nativas.
    """
    print(f"🔧 Ajustando volumen local a {desired_volume*100:.0f}%")
    
    # Crear un CFString para "BlackHole 2ch"
    def CFString(py_str):
        cf = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))
        cf.CFStringCreateWithCString.restype = ctypes.c_void_p
        cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
        kCFStringEncodingUTF8 = 0x08000100
        return cf.CFStringCreateWithCString(None, py_str.encode("utf-8"), kCFStringEncodingUTF8)
    
    bh_name_cf = CFString("BlackHole 2ch")
    # Obtener el UID real de BlackHole usando getDeviceUIDByName (como en el test exitoso)
    blackhole_uid_cf = lib.getDeviceUIDByName(bh_name_cf)
    if not blackhole_uid_cf:
        print("❌ No se encontró el UID para 'BlackHole 2ch'.")
        return
    print(f"[MACOS] BlackHole UID (CFStringRef): {blackhole_uid_cf}")
    
    # Obtener el ID del subdispositivo real (el que NO es BlackHole)
    subdevice_id = lib.getSubDeviceFromAggregate(blackhole_uid_cf)
    if subdevice_id == 0:
        print("❌ Error: subDeviceID es 0 (inválido). No se puede ajustar el volumen.")
        return
    print(f"[MACOS] subDeviceID obtenido: {subdevice_id}")
    
    # Ajustar el volumen llamando a la función nativa
    status = lib.SetDeviceVolume(subdevice_id, ctypes.c_float(desired_volume))
    if status == 0:
        print(f"✅ Volumen ajustado exitosamente a: {desired_volume*100:.0f}%")
    else:
        print(f"❌ Error al ajustar el volumen. Código de estado: {status}")

# ==========================
# 4) BlackHoleStreamReader (para captura de audio, ya implementado)
# ==========================

class BlackHoleStreamReader:
    """
    Captura audio desde BlackHole usando un InputStream con blocksize fijo.
    Inspirado en Stream_Reader, pero se forzará un blocksize de DEFAULT_BLOCKSIZE
    para igualar la frecuencia de callbacks del script pequeño.
    """

    def __init__(self, device=None, samplerate=None, channels=2, verbose=False):
        self.verbose = verbose
        self.device = device
        self.channels = channels
        self.samplerate = samplerate
        self.user_callback = None
        self.blocksize = DEFAULT_BLOCKSIZE
        self.stream = sd.InputStream(
            samplerate=self.samplerate,
            blocksize=self.blocksize,
            device=self.device,
            channels=self.channels,
            dtype=np.float32,
            latency='low',
            callback=self._internal_callback
        )
        self.samplerate = self.stream.samplerate
        self.device = self.stream.device
        self.updates_per_second = self.samplerate / self.blocksize
        dev_info = sd.query_devices(self.device)
        if self.verbose:
            print("=== BlackHoleStreamReader Info ===")
            print(f"Usando device index: {self.device} -> {dev_info['name']}")
            print(f"max_input_channels = {dev_info['max_input_channels']}, default samplerate = {dev_info['default_samplerate']}")
            print("==================================")
        print(f"[BlackHoleStreamReader] samplerate = {self.samplerate}, blocksize = {self.blocksize}, ~{self.updates_per_second:.2f} fps")

    def _internal_callback(self, indata, frames, time_info, status):
        if status and self.verbose:
            print(f"[_internal_callback] status: {status}")
        if self.user_callback:
            self.user_callback(indata, frames, time_info, status)

    def start_capture(self, user_callback=None):
        self.user_callback = user_callback
        print("\n--🎙  -- Iniciando stream real en BlackHole...\n")
        self.stream.start()

    def stop_capture(self):
        if self.stream and self.stream.active:
            print("👋  Deteniendo stream en BlackHole...")
            self.stream.stop()

# ==========================
# 5) Función capture_audio(user_callback)
# ==========================

def capture_audio(user_callback):
    """
    Función principal para capturar audio:
      - Obtiene la configuración nativa.
      - Encuentra el índice de BlackHole 2ch.
      - Crea un BlackHoleStreamReader con blocksize fijo (DEFAULT_BLOCKSIZE).
      - Inicia la captura con el callback del usuario.
    """
    config = get_audio_config()
    bh_index = find_blackhole_input_index()
    if bh_index is None:
        bh_index = config["device_index"]
        print("⚠️ Usando device_index de la configuración:", bh_index)

    reader = BlackHoleStreamReader(
        device=bh_index,
        samplerate=config["sample_rate"],
        channels=config["channels"],
        verbose=True
    )

    reader.start_capture(user_callback)
    print(f"🎙️ Capturando audio con blocksize={reader.blocksize}, device={reader.device} ...")
    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n🛑 Interrumpido por el usuario.")
    except Exception as e:
        print(f"❌ Error durante la captura: {e}")
    finally:
        reader.stop_capture()
        print("✅ Finalizado capture_audio (Stream_Reader style).")

# ==========================
# 6) Modo prueba
# ==========================

if __name__ == "__main__":
    # Ejemplo de cambio de volumen local
    print("🔊 Configuración de audio macOS:", get_audio_config())
    # Simulación de cambio de volumen: el host recibe un nuevo valor (por ejemplo, 0.8 para 80%)
    change_local_volume(0.8)
    # Aquí se podría mantener la aplicación corriendo, o bien esperar y cambiar nuevamente
    time.sleep(5)
    change_local_volume(0.3)