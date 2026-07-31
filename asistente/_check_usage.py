import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Check if generar_sql_llm is used in chat.py
with open(os.path.join(os.path.dirname(__file__), "chat.py"), "r") as f:
    if "generar_sql_llm" in f.read():
        print("generate_sql_llm used in chat.py")
    else:
        print("generate_sql_llm NOT used in chat.py")

# Check in ai_engine.py
with open(os.path.join(os.path.dirname(__file__), "ai_engine.py"), "r") as f:
    lines = f.readlines()
for i, line in enumerate(lines, 1):
    if "generar_sql_llm" in line:
        print(f"ai_engine.py line {i}: {line.rstrip()[:100]}")
