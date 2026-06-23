# 🐍 Tutor de Programação Python — Chatbot com IA Generativa na Oracle Cloud

> Aplicação web de um **tutor de Python** baseado em IA Generativa, construída em **Python + Streamlit**, alimentada por um modelo **open source da NVIDIA** (`meta/llama-3.3-70b-instruct`) e implantada em uma **máquina virtual na Oracle Cloud** com IP público.

🔗 **Aplicação em produção:** [http://146.235.61.186:8501](http://146.235.61.186:8501)

---

## 1. Introdução

### Objetivo da atividade

Avaliação prática da disciplina de **Produtos de GenAI**: desenvolver e implantar um **chatbot baseado em IA Generativa** utilizando um modelo open source da NVIDIA, com interface em **Streamlit** e publicação em uma **máquina virtual da Oracle Cloud**, acessível por meio de um endereço IP público.

### Visão geral da solução

Um **assistente virtual especializado em tutoria de programação Python**. O usuário interage por meio do navegador em uma interface estilo chat, fazendo perguntas que vão desde conceitos básicos da linguagem (variáveis, listas, funções) até tópicos avançados (POO, decorators, bibliotecas como NumPy, Pandas e FastAPI).

Cada mensagem é enviada — junto com um `SYSTEM_PROMPT` que define a especialidade e com o histórico da conversa — para um LLM hospedado nos servidores da NVIDIA, que devolve a resposta. A interface mantém o contexto da conversa enquanto a sessão estiver ativa.

---

## 2. Infraestrutura

- **Provedor:** Oracle Cloud Infrastructure (OCI) — *Always Free Tier*.
- **Shape da VM:** `VM.Standard.E2.1.Micro` (x86, AMD).
- **Sistema operacional:** Ubuntu 22.04 LTS.
- **vCPU / RAM / Disco:** 1 OCPU / 1 GB RAM / 47 GB Boot Volume.
- **IP público:** `146.235.61.186`.
- **Porta exposta:** `8501` (Streamlit), liberada na _Security List_ da VCN e no `iptables` da instância.
- **Acesso ao SO:** via SSH com chave pública (`ssh -i chave.key ubuntu@146.235.61.186`).
- **Acesso à aplicação:** via navegador em [`http://146.235.61.186:8501`](http://146.235.61.186:8501).
- **Persistência do serviço:** gerenciado por `systemd` (unit `chatbot.service`), com restart automático em falha e inicialização automática no boot.

---

## 3. Modelo Escolhido

- **Nome:** `meta/llama-3.3-70b-instruct`
- **Fornecedor:** disponibilizado via **NVIDIA API Catalog** (`https://integrate.api.nvidia.com/v1`).
- **Licença:** open source (Llama Community License).

### Justificativa da escolha

- **Qualidade em tarefas técnicas:** a família Llama 3.3 tem excelente desempenho em raciocínio, explicação de conceitos e geração de código — ideal para tutoria de programação.
- **70B parâmetros:** equilíbrio entre capacidade e custo.
- **Open source:** atende ao requisito da atividade.
- **Hospedagem na NVIDIA:** o modelo é servido pela própria NVIDIA, eliminando a necessidade de GPU local na VM da Oracle Cloud — a VM apenas consome a API.

### Principais características

- Família **Llama 3.3**, da Meta;
- 70 bilhões de parâmetros, otimizado para *instruction following*;
- Contexto longo (até 128k tokens);
- Excelente em geração e explicação de código;
- Compatível com a API estilo **OpenAI** (endpoint `/chat/completions`).

---

## 4. Desenvolvimento

### Arquitetura da aplicação

```
┌─────────────────┐   HTTP     ┌────────────────────────┐ chamada API ┌───────────────────────────┐
│    Navegador    │ ─────────► │ Streamlit (Python) na  │ ──────────► │ NVIDIA API Catalog        │
│ (usuário no chat)│ ◄───────── │ VM Oracle, porta 8501  │ ◄────────── │ meta/llama-3.3-70b-instruct│
└─────────────────┘            └────────────────────────┘             └───────────────────────────┘
```

Fluxo de uma interação:

1. O usuário digita uma pergunta no `st.chat_input`.
2. A pergunta é anexada ao `st.session_state.chat_history`.
3. O app monta o prompt concatenando o `SYSTEM_PROMPT` + o histórico da conversa.
4. O texto é enviado à NVIDIA via `chatlas.ChatOpenAICompletions`.
5. A resposta é exibida e adicionada ao histórico.

### Bibliotecas utilizadas

| Biblioteca         | Função                                                                 |
| ------------------ | ---------------------------------------------------------------------- |
| `streamlit`        | Interface web em formato chat, sessão e layout.                        |
| `chatlas`          | Cliente de alto nível para LLMs (`ChatOpenAICompletions`).             |
| `openai`           | Dependência transitiva usada pelo `chatlas` para falar com a NVIDIA.   |
| `python-dotenv`    | Carregamento da `NVIDIA_API_KEY` a partir do `.env`.                   |

### Estratégia de gerenciamento de credenciais

- A `NVIDIA_API_KEY` fica em um arquivo **`.env`** na VM — **nunca** commitado.
- `.gitignore` ignora `.env`; um `.env.example` é versionado como referência.
- Na VM, o `.env` recebe permissão `chmod 600` (somente o usuário dono pode ler).
- O `systemd` carrega o `.env` via `EnvironmentFile=` e injeta como variável de ambiente do processo.

---

## 5. Implantação

> Passo a passo completo está em **[`DEPLOY.md`](DEPLOY.md)** e nos comentários abaixo.

### Resumo do processo

1. Criar uma Compute Instance na OCI (Ubuntu 22.04, *Always Free*).
2. Configurar par de chaves SSH e baixar a chave privada.
3. Liberar a porta `8501/TCP` em duas camadas:
   - **Security List** da VCN (no painel da Oracle).
   - **iptables** dentro do Ubuntu (Oracle deixa o `iptables` bloqueando tudo por padrão).
4. Conectar via SSH e instalar `python3-venv`, `pip`, `git`.
5. Copiar o projeto via `scp` (ou clonar do GitHub depois que estiver no repositório).
6. Criar `venv`, instalar `requirements.txt`, criar `.env` com a chave.
7. Subir o serviço com **systemd** (`chatbot.service`) para resiliência.
8. Acessar em `http://<IP_PUBLICO>:8501`.

### Principais desafios encontrados

- **Firewall em duas camadas:** liberar só a Security List da VCN não basta; o Ubuntu da Oracle já vem com `iptables` bloqueando praticamente tudo. A regra de ACCEPT para a porta 8501 precisou ser inserida **antes** da regra default de REJECT (caso contrário ela era ignorada). A persistência foi feita com `netfilter-persistent`.
- **Subnet pública na VCN:** a primeira VM foi criada sem IP público porque a VNIC ficou em subnet privada. Foi necessário recriar usando uma _Public Subnet_ com a opção "Assign a public IPv4 address" marcada.
- **Manter o processo vivo:** rodar `streamlit run` no terminal SSH funciona, mas o processo morre ao fechar a sessão. A solução foi criar um **service do systemd**, que ainda dá log centralizado e reinício automático em falha.
- **VM pequena (1 GB RAM):** durante o `pip install` o terminal SSH chegou a cair por consumo de memória. A reconexão e re-execução do `pip install` resolveu (o pip detecta o que já foi baixado), mas em VMs muito pequenas pode ser necessário criar um arquivo de swap.
- **Gerenciamento de chave da API:** garantir que o `.env` não fosse para o GitHub e que tivesse permissão `600` na VM.

---

## 6. Discussão

### Lições aprendidas

- **Streamlit + chatlas** entregam uma experiência de chat funcional com pouquíssimo código.
- O `SYSTEM_PROMPT` é tão importante quanto a escolha do modelo na qualidade das respostas.
- Subir uma máquina completa com todas as configurações necessárias na Oracle Cloud é complexo.

### Possíveis melhorias futuras

- **Streaming de respostas** (token a token) para reduzir a latência percebida.
- **HTTPS** com Nginx + Let's Encrypt (a app hoje roda em HTTP).
- **Domínio personalizado** apontando para o IP público.
- **Persistência de histórico** em SQLite/Postgres para retomar conversas.
- **Execução segura de código Python** no próprio chat (sandbox).
- **Sistema de feedback** (👍/👎) para alimentar melhorias futuras do prompt.
- **Autenticação simples** para personalizar o nível das explicações por aluno.

---

## 🚀 Como executar localmente (desenvolvimento)

```bash
git clone <url-do-repo>.git
cd chatbot_python
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # edite e coloque sua NVIDIA_API_KEY
streamlit run app.py
```

Acesse `http://localhost:8501`.

---

## 📂 Estrutura do projeto

```
chatbot_python/
├── app.py                  # Aplicação Streamlit
├── requirements.txt        # Dependências Python
├── .env.example            # Modelo do arquivo de credenciais
├── .env                    # Credenciais reais (NÃO versionado)
├── .gitignore              # Arquivos ignorados pelo Git
├── .streamlit/
│   └── config.toml         # Config do Streamlit em produção
├── chatbot.service         # Unit do systemd para rodar na VM
├── DEPLOY.md               # Passo a passo de deploy na Oracle Cloud
└── README.md               # Este arquivo (relatório do projeto)
```

---

_Projeto desenvolvido como avaliação da disciplina de **Produtos de GenAI**._
