#!/usr/bin/env python3
import ctypes
from ctypes import (
    c_uint32,
    byref,
    create_string_buffer,
    sizeof,
    Structure
)

# Sección: helpers
core_audio = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")

class AudioObjectPropertyAddress(Structure):
    _pack_ = 1
    _fields_ = [
        ("mSelector", c_uint32),
        ("mScope",    c_uint32),
        ("mElement",  c_uint32),
    ]

kAudioObjectSystemObject          = c_uint32(0)
kAudioHardwarePropertyDevices     = c_uint32(0x64657623)  # 'dev#'
kAudioObjectPropertyScopeGlobal   = c_uint32(0x676c6f62)  # 'glob'
kAudioObjectPropertyElementMain   = c_uint32(0)

AudioObjectGetPropertyDataSize = core_audio.AudioObjectGetPropertyDataSize
AudioObjectGetPropertyDataSize.restype  = ctypes.c_int  # OSStatus
AudioObjectGetPropertyDataSize.argtypes = [
    c_uint32,
    ctypes.POINTER(AudioObjectPropertyAddress),
    c_uint32,
    ctypes.c_void_p,
    ctypes.POINTER(c_uint32)
]

AudioObjectGetPropertyData = core_audio.AudioObjectGetPropertyData
AudioObjectGetPropertyData.restype  = ctypes.c_int  # OSStatus
AudioObjectGetPropertyData.argtypes = [
    c_uint32,
    ctypes.POINTER(AudioObjectPropertyAddress),
    c_uint32,
    ctypes.c_void_p,
    ctypes.POINTER(c_uint32),
    ctypes.c_void_p
]

def enumerate_coreaudio_devices():
    address = AudioObjectPropertyAddress(
        kAudioHardwarePropertyDevices.value,
        kAudioObjectPropertyScopeGlobal.value,
        kAudioObjectPropertyElementMain.value
    )

    size = c_uint32(0)
    status = AudioObjectGetPropertyDataSize(
        kAudioObjectSystemObject.value,
        byref(address),
        0,
        None,
        byref(size)
    )

    if status != 0:
        return

    num_devices = size.value // sizeof(c_uint32)
    if num_devices == 0:
        return

    devices_array = create_string_buffer(size.value)

    status = AudioObjectGetPropertyData(
        kAudioObjectSystemObject.value,
        byref(address),
        0,
        None,
        byref(size),
        devices_array
    )

    if status != 0:
        return

    print(f"✅ Se encontraron {num_devices} dispositivos de audio.")
    for i in range(num_devices):
        dev_id = c_uint32.from_buffer(devices_array, i * sizeof(c_uint32)).value
        print(f" - Device ID[{i}]: {dev_id}")

# Sección: seed
def main():
    print("🔹 Enumerando dispositivos Xde CoreAudio...")
    enumerate_coreaudio_devices()

# Sección: main
if __name__ == "__main__":
    main()