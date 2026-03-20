#!/usr/bin/env python3
"""
QuickAnswer - Responde preguntas de opción múltiple en pantalla con Ctrl+X+X
Usa Groq (gratis en console.groq.com — 14,400 req/día)
Compatible con Linux, macOS y Windows
"""

import os
import sys
import time
import base64
import threading
import platform
import subprocess
from io import BytesIO

PLATFORM = platform.system()  # 'Linux', 'Darwin', 'Windows'

# Cargar .env si existe (sin dependencias externas)
_env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(_env_path):
    with open(_env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip())

# Solo necesario en Linux con X11
if PLATFORM == "Linux":
    os.environ.setdefault("PYNPUT_BACKEND", "xorg")

import mss
from PIL import Image
from groq import Groq
from pynput import keyboard


# ─── aqui va tu api key la tienes que crear en groq ───────────────────────────

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"  # visión, gratis en Groq

PROMPT = """Mira la captura de pantalla. Encuentra la pregunta de opción múltiple visible en pantalla.

Responde en este formato exacto:
RESPUESTA: [letra]
OPCIÓN: [texto completo de la opción]
RAZÓN: [explicación breve en una línea]

Si hay varias preguntas, responde la más prominente/reciente.
Si no hay pregunta de opción múltiple visible, responde: NO_PREGUNTA"""


# ─── Popups cross-platform ────────────────────────────────────────────────────
# macOS: osascript (notificaciones nativas, sin restricción de hilo)
# Windows/Linux: tkinter en hilo secundario

def _notify_macos(title: str, message: str):
    """Notificación nativa macOS via osascript. No bloqueante, sin restricción de hilo."""
    safe = message.replace('"', "'")
    safe_title = title.replace('"', "'")
    subprocess.Popen(
        ["osascript", "-e", f'display notification "{safe}" with title "{safe_title}"'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _popup_tkinter(title: str, message: str, timeout: int):
    """Popup tkinter en hilo. Solo para Windows/Linux."""
    import tkinter as tk

    should_close = threading.Event()

    def _run():
        root = tk.Tk()
        root.title(title)
        root.attributes("-topmost", True)
        root.resizable(False, False)
        root.configure(bg="#1e1e2e")
        root.geometry("520x210")

        frame = tk.Frame(root, bg="#1e1e2e", padx=18, pady=14)
        frame.pack(expand=True, fill="both")

        tk.Label(
            frame,
            text=message,
            wraplength=484,
            justify="left",
            bg="#1e1e2e",
            fg="#cdd6f4",
            font=("Helvetica", 11),
        ).pack(expand=True, fill="both")

        tk.Button(
            frame,
            text="OK",
            command=root.destroy,
            bg="#89b4fa",
            fg="#1e1e2e",
            relief="flat",
            padx=22,
            pady=5,
        ).pack(pady=(10, 0))

        def _check():
            if should_close.is_set():
                root.destroy()
            else:
                root.after(100, _check)

        root.after(timeout * 1000, root.destroy)
        root.after(100, _check)
        root.mainloop()

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return should_close  # llamar .set() para cerrar


def show_thinking():
    if PLATFORM == "Darwin":
        _notify_macos("QuickAnswer", "⏳ Analizando pantalla...")
        return None  # las notificaciones macOS se descartan solas
    else:
        return _popup_tkinter("QuickAnswer", "⏳ Analizando pantalla...", timeout=30)


def show_popup(text: str):
    if "NO_PREGUNTA" in text:
        title = "QuickAnswer"
        msg = "No se detectó pregunta de opción múltiple en pantalla."
    else:
        title = "QuickAnswer — Respuesta"
        msg = text

    if PLATFORM == "Darwin":
        _notify_macos(title, msg)
    else:
        _popup_tkinter(title, msg, timeout=15)


# ─── Hotkey Detector ──────────────────────────────────────────────────────────

class HotkeyDetector:
    def __init__(self, callback):
        self.callback = callback
        self.ctrl_held = False
        self.x_count = 0
        self.last_x_time = 0
        self.lock = threading.Lock()

    def on_press(self, key):
        with self.lock:
            if key in (keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                self.ctrl_held = True
                self.x_count = 0
                return
            try:
                if self.ctrl_held and hasattr(key, "char") and key.char == "x":
                    now = time.time()
                    if now - self.last_x_time < 0.8:
                        self.x_count += 1
                        if self.x_count >= 2:
                            self.x_count = 0
                            threading.Thread(target=self.callback, daemon=True).start()
                    else:
                        self.x_count = 1
                    self.last_x_time = now
            except AttributeError:
                pass

    def on_release(self, key):
        with self.lock:
            if key in (keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                self.ctrl_held = False
                self.x_count = 0


# ─── Screenshot ───────────────────────────────────────────────────────────────

def take_screenshot() -> str:
    with mss.mss() as sct:
        monitor = sct.monitors[0]
        screenshot = sct.grab(monitor)
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
        if img.width > 1920 or img.height > 1080:
            img.thumbnail((1920, 1080), Image.LANCZOS)
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return base64.standard_b64encode(buf.getvalue()).decode("utf-8")


# ─── Groq AI ──────────────────────────────────────────────────────────────────

def ask_ai(image_b64: str) -> str:
    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=300,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                    },
                    {"type": "text", "text": PROMPT},
                ],
            }
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("Respuesta vacía del modelo")
    return content.strip()


# ─── Main Flow ────────────────────────────────────────────────────────────────

def on_hotkey_triggered():
    print("⚡ Hotkey detectado — capturando pantalla...")
    thinking = show_thinking()
    try:
        image_b64 = take_screenshot()
        print("Consultando Groq...")
        answer = ask_ai(image_b64)
        print(f"Respuesta:\n{answer}\n")
    except Exception as e:
        answer = f"Error: {e}"
        print(answer)
    finally:
        if thinking is not None:
            thinking.set()
    show_popup(answer)


def main():
    if not GROQ_API_KEY:
        print("❌ Falta GROQ_API_KEY")
        print("   1. Ve a: https://console.groq.com/keys")
        print("   2. Crea una clave gratis")
        if PLATFORM == "Windows":
            print("   3. Ejecuta en CMD: set GROQ_API_KEY=gsk_...")
            print("      O en PowerShell: $env:GROQ_API_KEY='gsk_...'")
        else:
            print("   3. Ejecuta: export GROQ_API_KEY='gsk_...'")
        sys.exit(1)

    if PLATFORM == "Darwin":
        print("⚠️  macOS: asegúrate de dar permiso de Accesibilidad a Terminal (o a tu app de Python)")
        print("   Ajustes del Sistema → Privacidad y Seguridad → Accesibilidad\n")

    print("✅ QuickAnswer iniciado")
    print("   Hotkey: Ctrl + X + X")
    print("   Presiona Ctrl+C para salir\n")

    detector = HotkeyDetector(on_hotkey_triggered)
    with keyboard.Listener(
        on_press=detector.on_press,
        on_release=detector.on_release,
    ) as listener:
        try:
            listener.join()
        except KeyboardInterrupt:
            print("\n🛑 QuickAnswer detenido.")


if __name__ == "__main__":
    main()
