import os
import re
import time
import threading
import subprocess
from tkinter import filedialog
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES

SDK_ROOT = r"C:\Android"
ADB_PATH = os.path.join(SDK_ROOT, "platform-tools", "adb.exe")
EMULATOR_PATH = os.path.join(SDK_ROOT, "emulator", "emulator.exe")
AAPT2_PATH = os.path.join(SDK_ROOT, "build-tools", "34.0.0", "aapt2.exe")
AVD_NAME = "ApkRunnerDevice"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ApkRunnerApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)

        self.title("APK Runner - PC Android Başlatıcı")
        self.geometry("620x500")
        self.resizable(False, False)

        self.selected_apk = None
        self.is_running = False

        self._build_ui()

    def _build_ui(self):
        title = ctk.CTkLabel(self, text="APK Runner", font=ctk.CTkFont(size=24, weight="bold"))
        title.pack(pady=(20, 5))

        subtitle = ctk.CTkLabel(self, text=".apk dosyasını aşağıya sürükle veya seç", text_color="gray")
        subtitle.pack(pady=(0, 15))

        self.drop_frame = ctk.CTkFrame(self, width=540, height=130, corner_radius=12, border_width=2, border_color="#3B8ED0")
        self.drop_frame.pack(pady=10)
        self.drop_frame.pack_propagate(False)

        self.drop_label = ctk.CTkLabel(
            self.drop_frame,
            text="Buraya .APK dosyası bırak\nveya dosya seçmek için tıkla",
            font=ctk.CTkFont(size=15)
        )
        self.drop_label.pack(expand=True)

        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind("<<Drop>>", self.on_drop)
        self.drop_frame.bind("<Button-1>", lambda e: self.browse_apk())
        self.drop_label.bind("<Button-1>", lambda e: self.browse_apk())

        self.run_btn = ctk.CTkButton(
            self,
            text="APK'yı Kur ve Başlat",
            height=42,
            width=260,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
            command=self.start_pipeline
        )
        self.run_btn.pack(pady=15)

        self.progress = ctk.CTkProgressBar(self, width=540, mode="indeterminate")
        self.progress.pack(pady=(0, 10))
        self.progress.set(0)

        self.log_box = ctk.CTkTextbox(self, width=540, height=150, state="disabled", font=ctk.CTkFont(family="Consolas", size=12))
        self.log_box.pack(pady=(5, 15))

    def log(self, message):
        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", f"> {message}\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        self.after(0, _append)

    def on_drop(self, event):
        path = event.data.strip("{}")
        if path.lower().endswith(".apk") and os.path.isfile(path):
            self.set_apk(path)
        else:
            self.log("Hata: Lütfen geçerli bir .apk dosyası bırakın.")

    def browse_apk(self):
        path = filedialog.askopenfilename(filetypes=[("Android APK", "*.apk")])
        if path:
            self.set_apk(path)

    def set_apk(self, path):
        self.selected_apk = path
        filename = os.path.basename(path)
        self.drop_label.configure(text=f"Seçilen APK:\n{filename}", text_color="#4CC9F0")
        self.run_btn.configure(state="normal")
        self.log(f"Dosya hazır: {filename}")

    def start_pipeline(self):
        if self.is_running or not self.selected_apk:
            return
        self.is_running = True
        self.run_btn.configure(state="disabled")
        self.progress.start()
        threading.Thread(target=self._run_worker, daemon=True).start()

    def _finish_ui(self):
        def _reset():
            self.progress.stop()
            self.progress.set(0)
            self.run_btn.configure(state="normal")
            self.is_running = False
        self.after(0, _reset)

    def _run_cmd(self, cmd):
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

    def _get_package_name(self, apk_path):
        res = self._run_cmd([AAPT2_PATH, "dump", "badging", apk_path])
        match = re.search(r"package: name='([^']+)'", res.stdout)
        return match.group(1) if match else None

    def _is_device_connected(self):
        res = self._run_cmd([ADB_PATH, "devices"])
        lines = [line for line in res.stdout.splitlines() if "\tdevice" in line]
        return len(lines) > 0

    def _run_worker(self):
        try:
            for tool in (ADB_PATH, EMULATOR_PATH, AAPT2_PATH):
                if not os.path.exists(tool):
                    self.log(f"Eksik araç: {tool}")
                    self.log("SDK kurulumunun tamamlandığından emin olun.")
                    return

            self.log("APK paket bilgisi okunuyor...")
            package_name = self._get_package_name(self.selected_apk)
            if not package_name:
                self.log("Hata: APK paket adı okunamadı.")
                return
            self.log(f"Paket adı: {package_name}")

            if not self._is_device_connected():
                self.log(f"Emülatör ({AVD_NAME}) başlatılıyor...")
                subprocess.Popen(
                    [EMULATOR_PATH, "-avd", AVD_NAME, "-gpu", "angle_indirect", "-no-snapshot-load"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                self.log("Android'in tamamen açılması bekleniyor (ilk açılış 1-2 dk sürebilir)...")
                self._run_cmd([ADB_PATH, "wait-for-device"])

                while True:
                    boot = self._run_cmd([ADB_PATH, "shell", "getprop", "sys.boot_completed"])
                    if boot.stdout.strip() == "1":
                        break
                    time.sleep(2)
                self.log("Emülatör hazır!")
            else:
                self.log("Açık Android cihazı bulundu.")

            self.log("APK yükleniyor...")
            install_res = self._run_cmd([ADB_PATH, "install", "-r", self.selected_apk])
            if install_res.returncode != 0 or "Success" not in install_res.stdout:
                self.log(f"Kurulum hatası: {install_res.stderr or install_res.stdout}")
                return
            self.log("APK başarıyla kuruldu!")

            self.log(f"{package_name} başlatılıyor...")
            self._run_cmd([
                ADB_PATH, "shell", "monkey",
                "-p", package_name,
                "-c", "android.intent.category.LAUNCHER", "1"
            ])
            self.log("Uygulama açıldı!")

        except Exception as e:
            self.log(f"Beklenmeyen hata: {e}")
        finally:
            self._finish_ui()


if __name__ == "__main__":
    app = ApkRunnerApp()
    app.mainloop()
