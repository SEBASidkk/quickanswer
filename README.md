# QuickAnswer

Presiona **Ctrl + X + X** y la IA responde automáticamente la pregunta de opción múltiple que tengas en pantalla.

Compatible con **macOS**, **Windows** y **Linux**.

---

## Requisitos

- Python 3.10+
- Cuenta gratuita en [console.groq.com](https://console.groq.com)

---

## Instalación

```bash
pip install mss Pillow groq pynput
```

---

## Configuración

1. Crea tu API key gratis en [console.groq.com/keys](https://console.groq.com/keys)
2. Copia el archivo de ejemplo:
   ```bash
   cp .env.example .env
   ```
3. Abre `.env` y pega tu clave:
   ```
   GROQ_API_KEY=gsk_tu_clave_aqui
   ```

---

## Uso

**macOS / Linux**
```bash
./run.sh
```

**Windows** (CMD)
```cmd
set GROQ_API_KEY=gsk_tu_clave_aqui
python main.py
```

**Windows** (PowerShell)
```powershell
$env:GROQ_API_KEY = "gsk_tu_clave_aqui"
python main.py
```

Con el script corriendo, pon una pregunta de opción múltiple en pantalla y presiona **Ctrl + X + X** — aparece un popup con la respuesta en segundos.

---

## macOS — Permiso de Accesibilidad (obligatorio)

pynput necesita permiso para leer el teclado globalmente. Sin esto el hotkey no funciona.

1. Abre **Ajustes del Sistema → Privacidad y Seguridad → Accesibilidad**
2. Haz clic en **+** y agrega **Terminal** (o la app desde la que ejecutas Python)
3. Activa el interruptor junto a la app agregada
4. Reinicia el script

> Si usas VS Code o PyCharm para ejecutar el script, agrega esa app en lugar de Terminal.

---

## Notas por plataforma

| Plataforma | Popups | Hotkey | Notas |
|---|---|---|---|
| macOS | tkinter (nativo) | Ctrl + X + X | Requiere permiso de Accesibilidad |
| Windows | tkinter (nativo) | Ctrl + X + X | Sin configuración extra |
| Linux | tkinter | Ctrl + X + X | Requiere entorno gráfico (X11/Wayland) |

---

## Modelo

Usa `llama-4-maverick` de Groq — gratis, con visión, hasta 14,400 requests/día.
