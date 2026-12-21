# APK Runner

Windows üzerinde Android Emülatör kullanarak `.apk` dosyalarını sürükle-bırak yöntemiyle hızlıca kuran ve başlatan Python masaüstü aracı.

## Özellikler
- Sürükle-bırak veya dosya seçici ile `.apk` yükleme
- Emülatör kapalıysa otomatik başlatma
- `aapt2` ile paket adı okuma ve `adb` üzerinden otomatik kurulum/başlatma
- `CustomTkinter` ile koyu tema arayüz

## Gereksinimler
- Python 3.10+
- Android SDK (`platform-tools`, `emulator`, `build-tools`) ve kurulu bir AVD (`ApkRunnerDevice`)

## Kurulum ve Çalıştırma
```powershell
pip install -r requirements.txt
python app.py



