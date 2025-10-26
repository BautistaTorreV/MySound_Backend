#!/usr/bin/env python3
import time
from audio_capture.platforms.macos import macos

def test_change_volume():
    config = macos.get_audio_config()
    print("🔊 Configuración de audio macOS:", config)
    
    # Probar subir el volumen al 80%
    print("\n🔧 Probando cambiar volumen a 80%")
    macos.change_local_volume(0.8)
    print("Esperando 5 segundos para verificar...")
    time.sleep(5)
    
    # Probar bajar el volumen al 30%
    print("\n🔧 Probando cambiar volumen a 30%")
    macos.change_local_volume(0.3)
    print("Esperando 5 segundos para verificar...")
    time.sleep(5)

if __name__ == "__main__":
    test_change_volume()