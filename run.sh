#!/usr/bin/env bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Cargar .env si existe
if [ -f "$SCRIPT_DIR/.env" ]; then
    export $(grep -v '^#' "$SCRIPT_DIR/.env" | xargs)
fi

if [ -z "$GROQ_API_KEY" ]; then
    echo "❌ Falta GROQ_API_KEY"
    echo "   Copia .env.example a .env y pon tu clave"
    exit 1
fi

export PYTHONPATH="$HOME/.local/lib/python3.13/site-packages:$PYTHONPATH"
python3 "$SCRIPT_DIR/main.py"
