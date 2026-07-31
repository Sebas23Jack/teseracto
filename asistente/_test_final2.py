import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from asistente.chat import chat_responder

tests = [
    "ventas de este mes",
    "cual fue la venta mas alta",
    "cuantos productos tengo en inventario",
    "ventas facturadas",
    "cuanto vendio jhonnatan porras este mes",
    "plan de accion para mejorar ventas",
]

for q in tests:
    try:
        h, pdf = chat_responder(q, [])
        resp = h[-1]["content"]
        lines = resp.split("\n")
        nats = [l for l in lines if l.strip() and not l.startswith("|") and not l.startswith("**")]
        first_line = nats[0] if nats else lines[0]
        print(f"Q: {q[:35]}")
        print(f"R: {first_line[:120]}")
        print(f"  PDF: {'OK' if pdf else 'No'}")
        print()
    except Exception as e:
        print(f"Q: {q[:35]}")
        print(f"ERROR: {str(e)[:80]}")
        print()
