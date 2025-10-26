//
// macos.c
// Ejemplo de funciones para:
//   1) Detectar dispositivo de salida por defecto
//   2) Obtener su configuración (sample rate, canales, índice)
//   3) Verificar/instalar BlackHole
//   4) Crear un Aggregate Device (default + BlackHole) si no existe
//   5) Seleccionar el Aggregate Device como salida por defecto
//

#include <CoreAudio/CoreAudio.h>
#include <AudioToolbox/AudioToolbox.h>
#include <CoreFoundation/CoreFoundation.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <CoreAudio/CoreAudio.h>
#include <stdio.h>

#ifndef paramErr
#define paramErr -50
#endif

#ifndef memFullErr
#define memFullErr -108
#endif
// -----------------------------------------------------------
// Estructura básica para devolver la configuración de audio
// -----------------------------------------------------------
typedef struct {
    double sampleRate;
    int channels;
    int deviceIndex;     // Índice relativo a la enumeración local (útil para libs como sounddevice)
    char deviceUID[256]; // UID en texto
} MacOSAudioConfig;
AudioDeviceID findExistingAggregate(CFStringRef blackHoleUID);
// -----------------------------------------------------------
// Utilidad: obtiene la lista de dispositivos y devuelve su
// AudioDeviceID en la posición "index" (0,1,2...).
// También rellena 'outCount' con la cantidad total.
// -----------------------------------------------------------
static OSStatus getAllDevices(AudioDeviceID **outDeviceList, UInt32 *outCount)
{
    if (!outDeviceList || !outCount) {
        return paramErr;
    }

    AudioObjectPropertyAddress propertyAddress = {
        kAudioHardwarePropertyDevices,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };

    UInt32 dataSize = 0;
    OSStatus status = AudioObjectGetPropertyDataSize(kAudioObjectSystemObject,
                                                     &propertyAddress,
                                                     0,
                                                     NULL,
                                                     &dataSize);
    if (status != noErr) {
        return status;
    }

    UInt32 deviceCount = dataSize / sizeof(AudioDeviceID);
    AudioDeviceID *deviceIDs = (AudioDeviceID *)malloc(dataSize);
    if (!deviceIDs) {
        return memFullErr;
    }

    status = AudioObjectGetPropertyData(kAudioObjectSystemObject,
                                        &propertyAddress,
                                        0,
                                        NULL,
                                        &dataSize,
                                        deviceIDs);
    if (status != noErr) {
        free(deviceIDs);
        return status;
    }

    *outDeviceList = deviceIDs;
    *outCount = deviceCount;
    return noErr;
}

// -----------------------------------------------------------
// Devuelve el AudioDeviceID del dispositivo de salida por defecto
// -----------------------------------------------------------
 AudioDeviceID getDefaultOutputDeviceID(void)
{
    AudioDeviceID deviceID = kAudioObjectUnknown;
    UInt32 size = sizeof(deviceID);

    AudioObjectPropertyAddress address = {
        kAudioHardwarePropertyDefaultOutputDevice,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };

    OSStatus status = AudioObjectGetPropertyData(kAudioObjectSystemObject,
                                                 &address,
                                                 0,
                                                 NULL,
                                                 &size,
                                                 &deviceID);
    if (status != noErr) {
        printf("Error al obtener dispositivo por defecto: %d\n", (int)status);
        return kAudioObjectUnknown;
    }
    return deviceID;
}

// -----------------------------------------------------------
// Devuelve el UID (CFStringRef) de un AudioDeviceID dado
// -----------------------------------------------------------
 CFStringRef copyDeviceUID(AudioDeviceID deviceID)
{
    CFStringRef deviceUID = NULL;
    UInt32 size = sizeof(deviceUID);

    AudioObjectPropertyAddress address = {
        kAudioDevicePropertyDeviceUID,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };

    OSStatus status = AudioObjectGetPropertyData(deviceID,
                                                 &address,
                                                 0,
                                                 NULL,
                                                 &size,
                                                 &deviceUID);
    if (status != noErr || !deviceUID) {
        return NULL;
    }

    return deviceUID; // Retorna con refcount +1 (hay que CFRelease al usarlo)
}

// -----------------------------------------------------------
// Convierte CFStringRef a C-string (char*) en 'outBuffer'
// -----------------------------------------------------------
static void cfStringToCString(CFStringRef cfStr, char *outBuffer, size_t maxLen)
{
    if (!cfStr || !outBuffer || maxLen == 0) return;
    CFStringGetCString(cfStr, outBuffer, (CFIndex)maxLen, kCFStringEncodingUTF8);
}

// -----------------------------------------------------------
// Devuelve la frecuencia de muestreo nominal (double) de un dispositivo
// -----------------------------------------------------------
static double getDeviceSampleRate(AudioDeviceID deviceID)
{
    Float64 sampleRate = 0.0;
    UInt32 size = sizeof(sampleRate);

    AudioObjectPropertyAddress address = {
        kAudioDevicePropertyNominalSampleRate,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };

    OSStatus status = AudioObjectGetPropertyData(deviceID,
                                                 &address,
                                                 0,
                                                 NULL,
                                                 &size,
                                                 &sampleRate);
    if (status != noErr) {
        printf("Error al obtener sample rate: %d\n", (int)status);
        return 0.0;
    }
    return (double)sampleRate;
}

// -----------------------------------------------------------
// Devuelve el número de canales de salida de un dispositivo
// (si es estéreo -> 2, etc.)
// -----------------------------------------------------------
static int getDeviceOutputChannels(AudioDeviceID deviceID)
{
    // Para obtener el total de canales de salida,
    // leemos kAudioDevicePropertyStreamConfiguration
    AudioObjectPropertyAddress address = {
        kAudioDevicePropertyStreamConfiguration,
        kAudioDevicePropertyScopeOutput,
        kAudioObjectPropertyElementMain
    };

    UInt32 size = 0;
    OSStatus status = AudioObjectGetPropertyDataSize(deviceID, &address, 0, NULL, &size);
    if (status != noErr) {
        return 0;
    }

    AudioBufferList *bufferList = (AudioBufferList *)malloc(size);
    if (!bufferList) return 0;

    status = AudioObjectGetPropertyData(deviceID, &address, 0, NULL, &size, bufferList);
    if (status != noErr) {
        free(bufferList);
        return 0;
    }

    int channelCount = 0;
    for (UInt32 i = 0; i < bufferList->mNumberBuffers; ++i) {
        channelCount += bufferList->mBuffers[i].mNumberChannels;
    }

    free(bufferList);
    return channelCount;
}

// -----------------------------------------------------------
// Devuelve el índice (0,1,2...) del dispositivo con UID dado
// según el orden que retorna kAudioHardwarePropertyDevices.
// Esto suele ser útil para librerías tipo "sounddevice".
// -----------------------------------------------------------
static int getDeviceIndexByUID(CFStringRef uid)
{
    if (!uid) return -1;

    AudioDeviceID *deviceList = NULL;
    UInt32 deviceCount = 0;
    OSStatus status = getAllDevices(&deviceList, &deviceCount);
    if (status != noErr) {
        return -1;
    }

    int indexFound = -1;
    for (UInt32 i = 0; i < deviceCount; i++) {
        CFStringRef thisUID = copyDeviceUID(deviceList[i]);
        if (thisUID) {
            if (CFStringCompare(thisUID, uid, 0) == kCFCompareEqualTo) {
                indexFound = (int)i; // posición en la lista
                CFRelease(thisUID);
                break;
            }
            CFRelease(thisUID);
        }
    }

    free(deviceList);
    return indexFound;
}

// ----------------------------------------------------------------------
// Función auxiliar: busca un dispositivo por nombre (ej. "BlackHole 16ch")
// y devuelve su UID (CFStringRef). Si no lo encuentra, retorna NULL.
// ----------------------------------------------------------------------
CFStringRef getDeviceUIDByName(CFStringRef deviceNameToFind)
{
    // 1) Obtenemos la lista de todos los dispositivos
    AudioObjectPropertyAddress propertyAddress = {
        kAudioHardwarePropertyDevices,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };

    UInt32 dataSize = 0;
    OSStatus status = AudioObjectGetPropertyDataSize(kAudioObjectSystemObject,
                                                     &propertyAddress,
                                                     0,
                                                     NULL,
                                                     &dataSize);
    if (status != noErr) {
        printf("No se pudo obtener tamaño de la lista de dispositivos.\n");
        return NULL;
    }

    UInt32 deviceCount = dataSize / sizeof(AudioDeviceID);
    AudioDeviceID *deviceIDs = (AudioDeviceID *)malloc(dataSize);
    if (!deviceIDs) {
        return NULL;
    }

    status = AudioObjectGetPropertyData(kAudioObjectSystemObject,
                                        &propertyAddress,
                                        0,
                                        NULL,
                                        &dataSize,
                                        deviceIDs);
    if (status != noErr) {
        printf("No se pudo obtener la lista de dispositivos.\n");
        free(deviceIDs);
        return NULL;
    }

    // 2) Recorremos cada dispositivo para leer su nombre
    CFStringRef foundUID = NULL;
    for (UInt32 i = 0; i < deviceCount; ++i) {
        AudioDeviceID devID = deviceIDs[i];

        // Obtenemos el nombre (kAudioObjectPropertyName)
        CFStringRef deviceName = NULL;
        UInt32 nameSize = sizeof(deviceName);
        AudioObjectPropertyAddress nameAddress = {
            kAudioObjectPropertyName,
            kAudioObjectPropertyScopeGlobal,
            kAudioObjectPropertyElementMain
        };

        status = AudioObjectGetPropertyData(devID,
                                            &nameAddress,
                                            0,
                                            NULL,
                                            &nameSize,
                                            &deviceName);
        if (status == noErr && deviceName) {
            // Comparamos con el nombre que buscamos
            if (CFStringCompare(deviceName, deviceNameToFind, 0) == kCFCompareEqualTo) {
                // Si coincide, obtenemos el UID de este dispositivo
                AudioObjectPropertyAddress uidAddress = {
                    kAudioDevicePropertyDeviceUID,
                    kAudioObjectPropertyScopeGlobal,
                    kAudioObjectPropertyElementMain
                };
                CFStringRef devUID = NULL;
                UInt32 uidSize = sizeof(devUID);

                status = AudioObjectGetPropertyData(devID,
                                                    &uidAddress,
                                                    0,
                                                    NULL,
                                                    &uidSize,
                                                    &devUID);
                if (status == noErr && devUID) {
                    // Retenemos el UID para devolverlo
                    foundUID = (CFStringRef)CFRetain(devUID);
                    CFRelease(devUID);
                    CFRelease(deviceName);
                    break;
                }
            }
            CFRelease(deviceName);
        }
    }

    free(deviceIDs);
    return foundUID;
}

// -----------------------------------------------------------
// Instala BlackHole si no está disponible (completa).
// -----------------------------------------------------------
static void installBlackHoleIfNeeded(void)
{
    printf("Verificando si BlackHole 2ch está instalado...\n");

    // 1) Buscamos "BlackHole 16ch" por nombre
    CFStringRef blackHoleName = CFSTR("BlackHole 2ch");
    CFStringRef blackHoleUID = getDeviceUIDByName(blackHoleName);

    if (blackHoleUID) {
        // Si lo encontramos, no hacemos nada
        printf("✅ BlackHole 2ch ya está instalado y detectado.\n");
        CFRelease(blackHoleUID);
        return;
    }

    // 2) Si no se encontró, procedemos a la "instalación"
    printf("⚠️ BlackHole 2ch no se encontró. Iniciando instalación...\n");

    // Por ejemplo, llamamos a Homebrew:
    int ret = system("brew install blackhole-2ch");
    if (ret != 0) {
        printf("❌ Error instalando BlackHole con Homebrew (código %d). "
               "Verifique que Homebrew esté instalado y tenga permisos.\n", ret);
    } else {
        printf("✅ BlackHole 2ch instalado correctamente.\n");
    }

    // Como esto es un placeholder, no estamos validando la instalación con un getDeviceUIDByName()
    // posterior, pero podrías hacerlo y reiterar si no se detecta tras la instalación.
}

// -----------------------------------------------------------
// Verifica si ya existe un dispositivo agregado con subdispositivos
// (defaultDeviceUID + blackHoleUID). Si existe, retorna su AudioDeviceID,
// si no, retorna kAudioObjectUnknown.
// -----------------------------------------------------------
// -----------------------------------------------------------
// Verifica si ya existe un dispositivo agregado con subdispositivos
// (defaultDeviceUID + blackHoleUID). Si existe, retorna su AudioDeviceID,
// si no, retorna kAudioObjectUnknown.
// -----------------------------------------------------------
static bool aggregateContainsBlackHole(AudioDeviceID aggID, CFStringRef blackHoleUID) {
    AudioObjectPropertyAddress subListAddress = {
        kAudioAggregateDevicePropertyActiveSubDeviceList,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };
    UInt32 size = 0;
    OSStatus st = AudioObjectGetPropertyDataSize(aggID, &subListAddress, 0, NULL, &size);
    if (st != noErr || size == 0) return false;
    
    AudioDeviceID *subDevices = (AudioDeviceID *)malloc(size);
    if (!subDevices) return false;
    
    st = AudioObjectGetPropertyData(aggID, &subListAddress, 0, NULL, &size, subDevices);
    if (st != noErr) {
        free(subDevices);
        return false;
    }
    
    bool foundBlackHole = false;
    UInt32 subCount = size / sizeof(AudioDeviceID);
    for (UInt32 s = 0; s < subCount; s++) {
        CFStringRef subUID = copyDeviceUID(subDevices[s]);
        if (subUID) {
            if (CFStringCompare(subUID, blackHoleUID, 0) == kCFCompareEqualTo) {
                foundBlackHole = true;
                CFRelease(subUID);
                break;
            }
            CFRelease(subUID);
        }
    }
    free(subDevices);
    return foundBlackHole;
}




OSStatus SetDeviceVolume(AudioDeviceID deviceID, Float32 volume) {
    fprintf(stderr, "\n[DEBUG] SetDeviceVolume called with deviceID=%u, volume=%.2f\n", deviceID, volume);

    if (deviceID == 0) {
        fprintf(stderr, "[DEBUG] deviceID=0 -> Dispositivo inválido.\n");
        return -1;
    }

    // Intentar usar el volumen maestro virtual
    AudioObjectPropertyAddress masterVolumeAddress = {
    kAudioHardwareServiceDeviceProperty_VirtualMainVolume,
    kAudioObjectPropertyScopeOutput,
    kAudioObjectPropertyElementMain
    };

    if (AudioObjectHasProperty(deviceID, &masterVolumeAddress)) {
        OSStatus status = AudioObjectSetPropertyData(deviceID,
                                                     &masterVolumeAddress,
                                                     0,
                                                     NULL,
                                                     sizeof(volume),
                                                     &volume);
        if (status == noErr) {
            fprintf(stderr, "[DEBUG] Volumen maestro virtual ajustado con éxito.\n");
            return noErr;
        } else {
            fprintf(stderr, "[DEBUG] Error al ajustar el volumen maestro virtual: %d\n", (int)status);
            return status;
        }
    } else {
        // Si no está disponible, intentar establecer ambos canales al mismo valor.
        AudioObjectPropertyAddress leftAddress = {
            kAudioDevicePropertyVolumeScalar,
            kAudioObjectPropertyScopeOutput,
            1
        };
        AudioObjectPropertyAddress rightAddress = {
            kAudioDevicePropertyVolumeScalar,
            kAudioObjectPropertyScopeOutput,
            2
        };

        Boolean hasLeft = AudioObjectHasProperty(deviceID, &leftAddress);
        Boolean hasRight = AudioObjectHasProperty(deviceID, &rightAddress);
        fprintf(stderr, "[DEBUG] hasLeft=%d, hasRight=%d\n", hasLeft, hasRight);
        if (!hasLeft && !hasRight) {
            fprintf(stderr, "[DEBUG] El dispositivo no soporta ajuste de volumen (ni maestro ni canales individuales).\n");
            return kAudioHardwareUnsupportedOperationError;
        }
        OSStatus statusLeft = noErr, statusRight = noErr;
        if (hasLeft) {
            statusLeft = AudioObjectSetPropertyData(deviceID,
                                                    &leftAddress,
                                                    0,
                                                    NULL,
                                                    sizeof(volume),
                                                    &volume);
        }
        if (hasRight) {
            statusRight = AudioObjectSetPropertyData(deviceID,
                                                     &rightAddress,
                                                     0,
                                                     NULL,
                                                     sizeof(volume),
                                                     &volume);
        }
        if (statusLeft == noErr && statusRight == noErr) {
            fprintf(stderr, "[DEBUG] Volumen ajustado en ambos canales.\n");
            return noErr;
        } else {
            fprintf(stderr, "[DEBUG] Error ajustando canales: left=%d, right=%d\n", (int)statusLeft, (int)statusRight);
            return (statusLeft != noErr) ? statusLeft : statusRight;
        }
    }
}



AudioDeviceID getSubDeviceFromAggregate(CFStringRef blackHoleUID) {
    // Obtener el aggregate device usando findExistingAggregate (se espera que lo encuentre usando blackHoleUID)
    AudioDeviceID aggregateID = findExistingAggregate(blackHoleUID);
    if (aggregateID == kAudioObjectUnknown) {
        fprintf(stderr, "[DEBUG] No se encontró un dispositivo agregado válido.\n");
        return kAudioObjectUnknown;
    }
    
    // Preparar la propiedad para obtener la lista de subdispositivos activos
    AudioObjectPropertyAddress subListAddress = {
        kAudioAggregateDevicePropertyActiveSubDeviceList,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };
    
    UInt32 dataSize = 0;
    OSStatus status = AudioObjectGetPropertyDataSize(aggregateID, &subListAddress, 0, NULL, &dataSize);
    if (status != noErr || dataSize == 0) {
        fprintf(stderr, "[DEBUG] Error al obtener tamaño de la lista de subdispositivos activos o lista vacía. Código: %d\n", (int)status);
        return kAudioObjectUnknown;
    }
    
    // Reservar un buffer para el arreglo de AudioDeviceID
    AudioDeviceID *subDevices = (AudioDeviceID *)malloc(dataSize);
    if (!subDevices) {
        fprintf(stderr, "[DEBUG] Error al asignar memoria para el arreglo de subdispositivos.\n");
        return kAudioObjectUnknown;
    }
    
    status = AudioObjectGetPropertyData(aggregateID, &subListAddress, 0, NULL, &dataSize, subDevices);
    if (status != noErr) {
        fprintf(stderr, "[DEBUG] Error al obtener la lista de subdispositivos. Código: %d\n", (int)status);
        free(subDevices);
        return kAudioObjectUnknown;
    }
    
    // Calcular la cantidad de subdispositivos
    UInt32 subCount = dataSize / sizeof(AudioDeviceID);
    fprintf(stderr, "[DEBUG] FullSubDeviceList reporta %u elementos.\n", subCount);
    
    AudioDeviceID desiredSubDevice = kAudioObjectUnknown;
    for (UInt32 s = 0; s < subCount; s++) {
        AudioDeviceID subID = subDevices[s];
        fprintf(stderr, "[DEBUG] Iteración %u: subID = %u\n", s, subID);
        
        CFStringRef subUID = copyDeviceUID(subID);
        if (subUID) {
            char uidBuf[256] = {0};
            if (CFStringGetCString(subUID, uidBuf, sizeof(uidBuf), kCFStringEncodingUTF8)) {
                fprintf(stderr, "[DEBUG] subID %u tiene UID: %s\n", subID, uidBuf);
            } else {
                fprintf(stderr, "[DEBUG] No se pudo convertir UID de subID %u a C-string.\n", subID);
            }
            
            if (CFStringCompare(subUID, blackHoleUID, 0) != kCFCompareEqualTo) {
                desiredSubDevice = subID;
                fprintf(stderr, "[DEBUG] Se selecciona subID %u como deseado (no coincide con BlackHole UID).\n", subID);
                CFRelease(subUID);
                break;
            }
            CFRelease(subUID);
        } else {
            fprintf(stderr, "[DEBUG] copyDeviceUID retornó NULL para subID %u\n", subID);
        }
    }
    
    free(subDevices);
    fprintf(stderr, "[DEBUG] getSubDeviceFromAggregate: aggregateID=%u, subDeviceID=%u\n", aggregateID, desiredSubDevice);
    return desiredSubDevice;
}



AudioDeviceID findExistingAggregate(CFStringRef blackHoleUID)
{
    // Obtener el dispositivo de salida por defecto
    AudioDeviceID defaultID = getDefaultOutputDeviceID();
    AudioClassID defaultClass = 0;
    UInt32 size = sizeof(defaultClass);
    AudioObjectPropertyAddress classAddress = {
        kAudioObjectPropertyClass,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };
    
    // Si el default es un aggregate y contiene BlackHole, lo usamos
    if (AudioObjectGetPropertyData(defaultID, &classAddress, 0, NULL, &size, &defaultClass) == noErr &&
        defaultClass == kAudioAggregateDeviceClassID &&
        aggregateContainsBlackHole(defaultID, blackHoleUID)) {
        return defaultID;
    }
    
    // Si no, recorremos todos los dispositivos para encontrar uno que sea aggregate y contenga BlackHole
    AudioDeviceID *deviceList = NULL;
    UInt32 deviceCount = 0;
    if (getAllDevices(&deviceList, &deviceCount) != noErr) {
        return kAudioObjectUnknown;
    }
    
    AudioDeviceID foundAggregate = kAudioObjectUnknown;
    for (UInt32 i = 0; i < deviceCount; i++) {
        AudioDeviceID devID = deviceList[i];
        AudioClassID classID = 0;
        size = sizeof(classID);
        if (AudioObjectGetPropertyData(devID, &classAddress, 0, NULL, &size, &classID) != noErr ||
            classID != kAudioAggregateDeviceClassID) {
            continue;
        }
        if (aggregateContainsBlackHole(devID, blackHoleUID)) {
            foundAggregate = devID;
            break;
        }
    }
    
    free(deviceList);
    return foundAggregate;
}
// -----------------------------------------------------------
// Crea un dispositivo agregado con defaultDeviceUID como maestro
// y blackHoleUID como segundo subdispositivo. Retorna su AudioDeviceID
// o kAudioObjectUnknown si falla.
// -----------------------------------------------------------
static AudioDeviceID createAggregateDevice(CFStringRef defaultDeviceUID,
                                             CFStringRef blackHoleUID,
                                             CFStringRef defaultDeviceName)
{
    // Lista mutable de subdispositivos
    CFMutableArrayRef subDeviceList = CFArrayCreateMutable(kCFAllocatorDefault,
                                                           0,
                                                           &kCFTypeArrayCallBacks);
    // Diccionario para el subdispositivo maestro
    CFMutableDictionaryRef masterSubDeviceDict = CFDictionaryCreateMutable(
        kCFAllocatorDefault, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFDictionarySetValue(masterSubDeviceDict,
                         CFSTR(kAudioSubDeviceUIDKey),
                         defaultDeviceUID);
    CFArrayAppendValue(subDeviceList, masterSubDeviceDict);
    CFRelease(masterSubDeviceDict);

    // Diccionario para el subdispositivo BlackHole
    CFMutableDictionaryRef secondSubDeviceDict = CFDictionaryCreateMutable(
        kCFAllocatorDefault, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFDictionarySetValue(secondSubDeviceDict,
                         CFSTR(kAudioSubDeviceUIDKey),
                         blackHoleUID);
    CFArrayAppendValue(subDeviceList, secondSubDeviceDict);
    CFRelease(secondSubDeviceDict);

    // Diccionario global para describir el nuevo dispositivo agregado
    CFMutableDictionaryRef aggregateDeviceDict = CFDictionaryCreateMutable(
        kCFAllocatorDefault, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);

    // Formateamos el nombre: "MySound with <defaultDeviceName>"
    CFStringRef aggregateName = CFStringCreateWithFormat(kCFAllocatorDefault, NULL, CFSTR("MySound with %@"), defaultDeviceName);
    CFDictionarySetValue(aggregateDeviceDict,
                         CFSTR(kAudioAggregateDeviceNameKey),
                         aggregateName);
    CFRelease(aggregateName);

    // UID arbitrario para el dispositivo agregado
    CFDictionarySetValue(aggregateDeviceDict,
                         CFSTR(kAudioAggregateDeviceUIDKey),
                         CFSTR("MyAggregateDeviceUID"));

    // Asignamos la lista de subdispositivos
    CFDictionarySetValue(aggregateDeviceDict,
                         CFSTR(kAudioAggregateDeviceSubDeviceListKey),
                         subDeviceList);

    // Indicamos cuál es el subdispositivo maestro
    CFDictionarySetValue(aggregateDeviceDict,
                         CFSTR(kAudioAggregateDeviceMasterSubDeviceKey),
                         defaultDeviceUID);

    // Indicamos que está "apilado"
    int one = 1;
    CFNumberRef oneRef = CFNumberCreate(kCFAllocatorDefault, kCFNumberIntType, &one);
    CFDictionarySetValue(aggregateDeviceDict,
                         CFSTR(kAudioAggregateDeviceIsStackedKey),
                         oneRef);
    CFRelease(oneRef);

    // Crear el dispositivo agregado
    AudioDeviceID newDeviceID = kAudioObjectUnknown;
    OSStatus status = AudioHardwareCreateAggregateDevice(aggregateDeviceDict, &newDeviceID);

    CFRelease(subDeviceList);
    CFRelease(aggregateDeviceDict);

    if (status != noErr) {
        printf("Error creando dispositivo agregado: %d\n", (int)status);
        return kAudioObjectUnknown;
    }

    printf("Dispositivo agregado creado correctamente (ID = %u)\n", newDeviceID);
    return newDeviceID;
}

// -----------------------------------------------------------
// Selecciona un AudioDeviceID como dispositivo de salida por defecto
// -----------------------------------------------------------
static OSStatus setDefaultOutputDevice(AudioDeviceID deviceID)
{
    AudioObjectPropertyAddress address = {
        kAudioHardwarePropertyDefaultOutputDevice,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
    };
    
    UInt32 size = sizeof(deviceID);
    OSStatus status = AudioObjectSetPropertyData(kAudioObjectSystemObject,
                                                 &address,
                                                 0,
                                                 NULL,
                                                 size,
                                                 &deviceID);
    if (status != noErr) {
        printf("Error al establecer el dispositivo por defecto: %d\n", (int)status);
    }
    printf("Se estableció el dispositivo por defecto correctamente\n");
    fflush(stdout);
    return status;
}

// -----------------------------------------------------------
// Función principal a exponer:
//  1) Detecta dispositivo por defecto
//  2) Obtiene config (sample rate, canales, índice, UID en texto)
//  3) Verifica/instala BlackHole
//  4) Crea/encuentra el Aggregate Device
//  5) Lo selecciona como default
//  6) Devuelve la configuración (sample rate, canales, deviceIndex, etc.)
// -----------------------------------------------------------
MacOSAudioConfig setupMacOSAudio(void)
{
    MacOSAudioConfig config;
    memset(&config, 0, sizeof(MacOSAudioConfig));

    // (Dentro de setupMacOSAudio)

  // 1) Obtenemos el dispositivo por defecto
  AudioDeviceID defaultID = getDefaultOutputDeviceID();
  if (defaultID == kAudioObjectUnknown) {
    printf("No se encontró dispositivo de salida por defecto.\n");
    return config; // retornará con ceros
  }

  // 2) Obtener configuración
  config.sampleRate = getDeviceSampleRate(defaultID);
  config.channels   = getDeviceOutputChannels(defaultID);

  // Obtenemos el UID del dispositivo por defecto
  CFStringRef defaultUID = copyDeviceUID(defaultID);
  if (!defaultUID) {
    printf("No se pudo leer UID del dispositivo por defecto.\n");
    return config;
  }
  cfStringToCString(defaultUID, config.deviceUID, sizeof(config.deviceUID));

  // Obtenemos el índice del dispositivo en la enumeración
  config.deviceIndex = getDeviceIndexByUID(defaultUID);

  // NUEVO: Obtenemos el nombre del dispositivo por defecto
  CFStringRef defaultName = NULL;
  {
      UInt32 nameSize = sizeof(defaultName);
      AudioObjectPropertyAddress nameAddress = {
        kAudioObjectPropertyName,
        kAudioObjectPropertyScopeGlobal,
        kAudioObjectPropertyElementMain
      };
      OSStatus status = AudioObjectGetPropertyData(defaultID,
                                                 &nameAddress,
                                                 0,
                                                 NULL,
                                                 &nameSize,
                                                 &defaultName);
      if (status != noErr || !defaultName) {
        printf("No se pudo obtener el nombre del dispositivo por defecto.\n");
        // Podemos asignar un nombre genérico de fallback
        defaultName = CFSTR("Unknown Device");
      }
   }

  // 3) Verificar e instalar BlackHole si no existe
  installBlackHoleIfNeeded();

  // 4) Obtener el UID real de "BlackHole 2ch"
  CFStringRef blackHoleName = CFSTR("BlackHole 2ch");
  CFStringRef blackHoleUID = getDeviceUIDByName(blackHoleName);
  if (!blackHoleUID) {
    printf("⚠️ No se encontró el dispositivo 'BlackHole 2ch'. Abortando.\n");
    CFRelease(defaultUID);
    CFRelease(defaultName);
    return config;
  }

  // 5) Verificar si ya existe un agregado con defaultUID + blackHoleUID
  AudioDeviceID aggregateID = findExistingAggregate(blackHoleUID);
  if (aggregateID == kAudioObjectUnknown) {
    printf("No existe un dispositivo agregado con default + BlackHole. Creando...\n");
    fflush(stdout);
    aggregateID = createAggregateDevice(defaultUID, blackHoleUID, defaultName);
  } else {
    printf("Ya existe un dispositivo agregado con default + BlackHole. ID = %u\n", aggregateID);
  }

  // 6) Seleccionar ese agregado como default (si se creó o existe)
  if (aggregateID != kAudioObjectUnknown) {
      setDefaultOutputDevice(aggregateID);
  }

  // Liberar
  CFRelease(blackHoleUID);
  CFRelease(defaultUID);
  CFRelease(defaultName);

  return config;
  }

// -----------------------------------------------------------
// Ejemplo de "main" de prueba (opcional).
// En producción, podrías compilar este archivo como librería
// y llamar a setupMacOSAudio() desde tu app.
// -----------------------------------------------------------
#ifdef TEST_MACOS_C
int main(void)
{
    MacOSAudioConfig cfg = setupMacOSAudio();
    printf("Configuración detectada:\n");
    printf(" - Sample Rate : %.2f\n", cfg.sampleRate);
    printf(" - Canales     : %d\n", cfg.channels);
    printf(" - Device UID  : %s\n", cfg.deviceUID);
    printf(" - Device Index: %d\n", cfg.deviceIndex);

    return 0;
}
#endif