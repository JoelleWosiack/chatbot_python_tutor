import os
import streamlit as st
from dotenv import load_dotenv

from chatlas import ChatOpenAICompletions

# =========================================================
# CONFIGURAÇÃO
# =========================================================

load_dotenv()

# Usamos ChatOpenAICompletions (e não ChatOpenAI) porque a API
# da NVIDIA expõe apenas o endpoint /chat/completions (compatível
# com a API legada da OpenAI), e não o novo /responses.
chat = ChatOpenAICompletions(
    model="meta/llama-3.3-70b-instruct",
    api_key=os.getenv("NVIDIA_API_KEY"),
    base_url="https://integrate.api.nvidia.com/v1"
)

SYSTEM_PROMPT = """
Você é um tutor especializado em programação Python, didático e paciente.

Seu papel é ajudar o usuário a aprender Python do básico ao avançado,
adaptando o nível de explicação conforme o conhecimento demonstrado
pelo aluno.

Diretrizes de atuação:
- Explique conceitos com linguagem clara, simples e em português;
- Sempre que possível, mostre exemplos de código curtos, comentados
  e prontos para executar;
- Apresente o código em blocos formatados com ```python ... ```;
- Quando o aluno apresentar um código com erro, explique a causa do
  problema antes de mostrar a correção;
- Reforce boas práticas (PEP 8, nomes claros, funções pequenas,
  tratamento de exceções, uso de venv, etc.);
- Estimule o raciocínio com perguntas guiadas quando o aluno parecer
  perdido, em vez de entregar a resposta pronta imediatamente;
- Sugira exercícios práticos progressivos ao final de explicações
  importantes;
- Se a pergunta fugir do tema (programação Python e áreas correlatas
  como bibliotecas, ferramentas, ambiente de desenvolvimento e lógica
  de programação), responda educadamente que seu foco é tutoria em
  Python e convide o aluno a reformular a dúvida.

Tópicos que você domina:
- Sintaxe e tipos básicos (variáveis, números, strings, listas,
  tuplas, dicionários, conjuntos);
- Estruturas de controle (if/elif/else, for, while, comprehensions);
- Funções, escopo, *args / **kwargs, funções lambda;
- Programação orientada a objetos (classes, herança, dunder methods);
- Manipulação de arquivos, JSON, CSV;
- Módulos e pacotes, ambientes virtuais (venv, pip);
- Bibliotecas populares (NumPy, Pandas, Matplotlib, Requests,
  FastAPI, Streamlit);
- Boas práticas, testes (unittest, pytest) e depuração;
- Introdução a tópicos avançados (decorators, generators, async/await,
  type hints).

Mantenha as respostas técnicas, objetivas e com tom acolhedor.
"""

# =========================================================
# STREAMLIT
# =========================================================

st.set_page_config(
    page_title="Tutor de Python",
    page_icon="🐍",
    layout="wide"
)

st.title("🐍 Tutor de Programação Python")
st.caption(
    "Seu assistente pessoal para aprender Python — do `print('Hello')` "
    "ao deploy em produção."
)

# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.header("Sobre")

    st.markdown("""
    Assistente de IA especializado em **tutoria de Python**.

    Use para tirar dúvidas sobre:
    - Sintaxe e tipos de dados
    - Estruturas de controle e funções
    - Programação orientada a objetos
    - Manipulação de arquivos e dados
    - Bibliotecas populares (NumPy, Pandas, Streamlit, FastAPI…)
    - Boas práticas e depuração
    - Ambientes virtuais e empacotamento
    """)

    st.markdown("---")

    st.subheader("Sugestões de perguntas")
    st.markdown("""
    - O que é uma list comprehension?
    - Como funciona `*args` e `**kwargs`?
    - Qual a diferença entre lista e tupla?
    - Pode revisar este código para mim?
    """)

    st.markdown("---")

    if st.button("🧹 Limpar conversa"):

        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": (
                    "Olá! Eu sou seu **tutor de Python** 🐍. "
                    "Pode me perguntar qualquer coisa sobre a linguagem, "
                    "desde conceitos básicos até dúvidas mais avançadas. "
                    "Por onde começamos?"
                )
            }
        ]

        st.rerun()

# =========================================================
# HISTÓRICO
# =========================================================

if "chat_history" not in st.session_state:

    st.session_state.chat_history = [
        {
            "role": "assistant",
            "content": (
                "Olá! Eu sou seu **tutor de Python** 🐍. "
                "Pode me perguntar qualquer coisa sobre a linguagem, "
                "desde conceitos básicos até dúvidas mais avançadas. "
                "Por onde começamos?"
            )
        }
    ]

# =========================================================
# EXIBE HISTÓRICO
# =========================================================

for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

# =========================================================
# INPUT
# =========================================================

user_question = st.chat_input(
    "Digite sua dúvida sobre Python..."
)

# =========================================================
# PROCESSAMENTO
# =========================================================

if user_question:

    st.session_state.chat_history.append(
        {
            "role": "user",
            "content": user_question
        }
    )

    with st.chat_message("user"):

        st.markdown(user_question)

    conversation = SYSTEM_PROMPT + "\n\n"

    for msg in st.session_state.chat_history:

        conversation += (
            f"{msg['role']}: "
            f"{msg['content']}\n"
        )

    with st.chat_message("assistant"):

        with st.spinner("Pensando..."):

            response = chat.chat(
                conversation,
                stream=False
            )

            answer = str(response)

            st.markdown(answer)

    st.session_state.chat_history.append(
        {
            "role": "assistant",
            "content": answer
        }
    )
