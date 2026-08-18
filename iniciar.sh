#!/bin/bash
# Arranca Django + Gradio apuntando a suencarguito.de
echo "=========================================="
echo "  TESERACTO - suencarguito.de"
echo "  Django:   http://suencarguito.de:8000"
echo "  Asistente: http://suencarguito.de:7860"
echo "=========================================="

pkill -f "manage.py runserver" 2>/dev/null
pkill -f "gradio-asistente" 2>/dev/null
sleep 1

python manage.py migrate --noinput 2>/dev/null
python manage.py runserver 0.0.0.0:8000
