import sys, os
sys.path.insert(0, '.')
os.environ['DJANGO_SETTINGS_MODULE'] = 'teseracto.settings'
from asistente.app import chat_responder

history = []
history, pdf = chat_responder('Cuantos productos tengo en inventario?', [])
print("Mensajes:", len(history))
for msg in history:
    role = msg["role"]
    content = msg["content"][:200]
    print(f"  [{role}]: {content}")
print("PDF:", pdf)
