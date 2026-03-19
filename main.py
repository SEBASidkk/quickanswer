#!/usr/bin/env python3
"""
QuickAnswer - Responde preguntas de opción múltiple en pantalla con Ctrl+X+X
Usa Groq (gratis en console.groq.com — 14,400 req/día)
"""

import os
import sys
import time
import base64
import threading
import subprocess
from io import BytesIO

os.environ.setdefault("PYNPUT_BACKEND", "xorg")

import mss
from PIL import Image
from groq import Groq
from pynput import keyboard


# ─── aqui va tu api key la tienes que crear en groq ───────────────────────────────────────────────────────────

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
MODEL = "meta-llama/llama-4-maverick-17b-128e-instruct"  # más capaz, visión, gratis en Groq

PROMPT = """Mira la captura de pantalla. Encuentra la pregunta de opción múltiple visible en pantalla.

Responde en este formato exacto:
RESPUESTA: [letra]
OPCIÓN: [texto completo de la opción]
RAZÓN: [explicación breve en una línea]

Si hay varias preguntas, responde la más prominente/reciente.
Si no hay pregunta de opción múltiple visible, responde: NO_PREGUNTA"""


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


# ─── Popups ───────────────────────────────────────────────────────────────────

def show_thinking():
    return subprocess.Popen(
        ["zenity", "--info", "--title", "QuickAnswer",
         "--text", "⏳ Analizando pantalla...",
         "--timeout", "30", "--width", "300", "--no-markup"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def show_popup(text: str):
    if "NO_PREGUNTA" in text:
        title = "QuickAnswer"
        msg = "No se detectó pregunta de opción múltiple en pantalla."
    else:
        title = "✓ QuickAnswer"
        msg = text
    subprocess.Popen(
        ["zenity", "--info", "--title", title,
         "--text", msg, "--timeout", "15", "--width", "500", "--no-markup"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


# ─── Main Flow ────────────────────────────────────────────────────────────────

def on_hotkey_triggered():
    print("⚡ Hotkey detectado — capturando pantalla...")
    thinking_proc = show_thinking()
    try:
        image_b64 = take_screenshot()
        print("Consultando Groq...")
        answer = ask_ai(image_b64)
        print(f"Respuesta:\n{answer}\n")
    except Exception as e:
        answer = f"Error: {e}"
        print(f"{answer}")
    finally:
        try:
            thinking_proc.terminate()
        except Exception:
            pass
    show_popup(answer)


def main():
    if not GROQ_API_KEY:
        print(" Falta GROQ_API_KEY")
        print("   1. Ve a: https://console.groq.com/keys")
        print("   2. Crea una clave gratis")
        print("   3. Ejecuta: export GROQ_API_KEY='gsk_...'")
        sys.exit(1)

    print(" QuickAnswer iniciado (Groq - llama-4-scout)")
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
            print("\n QuickAnswer detenido.")


if __name__ == "__main__":
    main()
