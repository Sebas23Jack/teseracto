import sys
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import gradio as gr
from asistente.chat import chat_responder, WELCOME


with gr.Blocks(title="Teseracto — Asistente Inteligente") as demo:
    gr.Markdown("# Teseracto Engine — Asistente Inteligente")
    gr.Markdown("*Analisis inteligente de tu negocio con IA*")

    with gr.Row():
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(
                value=[{"role": "assistant", "content": WELCOME}],
                height=500,
                label="Chat",
            )
        with gr.Column(scale=1):
            gr.Markdown("### Como funciona")
            gr.Markdown(
                "- Escribe tu pregunta en lenguaje natural\n"
                "- El asistente busca los datos automaticamente\n"
                "- Recibes un analisis con recomendaciones\n"
                "- Descarga reportes en PDF\n\n"
                "**Comandos:**\n"
                "- `esquema` - ver tablas\n"
                "- `ayuda` - informacion"
            )
            pdf_output = gr.File(label="Reporte PDF", interactive=False)

    with gr.Row():
        msg_input = gr.Textbox(
            placeholder="Escribe tu pregunta aqui...",
            lines=2,
            label="",
            scale=5,
        )
        send_btn = gr.Button("Enviar", variant="primary", scale=1)

    def responder(msg, history):
        if not msg or not msg.strip():
            return history, "", None
        history, pdf = chat_responder(msg, history)
        return history, "", pdf

    send_btn.click(responder, [msg_input, chatbot], [chatbot, msg_input, pdf_output])
    msg_input.submit(responder, [msg_input, chatbot], [chatbot, msg_input, pdf_output])

    clear_btn = gr.Button("Limpiar")
    clear_btn.click(
        lambda: ([{"role": "assistant", "content": WELCOME}], None),
        None,
        [chatbot, pdf_output],
    )


if __name__ == "__main__":
    from asistente.config import DB_CONFIG
    print("=" * 50)
    print("  TESERACTO ENGINE — Asistente Inteligente")
    print(f"  BD: {DB_CONFIG['database']} @ {DB_CONFIG['host']}")
    print("  URL: http://localhost:7860")
    print("=" * 50)
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        show_error=True,
    )
