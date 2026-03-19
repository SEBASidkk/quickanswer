# QuickAnswer

Presiona **Ctrl + X + X** y la IA responde automáticamente la pregunta de opción múltiple que tengas en pantalla.

## Requisitos

- Python 3.10+
- Linux con entorno gráfico (X11)
- Cuenta gratuita en [console.groq.com](https://console.groq.com)

## Instalación

```bash
pip install mss Pillow groq pynput
```

> Si no tienes pip: `curl -sS https://bootstrap.pypa.io/get-pip.py | python3 - --user`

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

## Uso

```bash
./run.sh
```

Con el script corriendo, pon una pregunta de opción múltiple en pantalla y presiona **Ctrl + X + X** — aparece un popup con la respuesta en segundos.

## Modelo

Usa `llama-4-maverick` de Groq — gratis, con visión, hasta 1,000 requests/día.
