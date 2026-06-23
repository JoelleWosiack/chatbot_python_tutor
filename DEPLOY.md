# 📦 Guia de Deploy na Oracle Cloud

Passo a passo detalhado para publicar o chatbot em uma **VM da Oracle Cloud**, acessível por IP público.

---

## Sumário

1. [Criar conta na Oracle Cloud](#1-criar-conta-na-oracle-cloud)
2. [Criar a Compute Instance (VM)](#2-criar-a-compute-instance-vm)
3. [Liberar a porta 8501 na Security List](#3-liberar-a-porta-8501-na-security-list-vcn)
4. [Conectar via SSH](#4-conectar-via-ssh)
5. [Preparar o sistema operacional](#5-preparar-o-sistema-operacional-ubuntu)
6. [Liberar a porta 8501 no firewall do Ubuntu](#6-liberar-a-porta-8501-no-firewall-do-ubuntu-iptables)
7. [Copiar os arquivos do projeto para a VM](#7-copiar-os-arquivos-do-projeto-para-a-vm)
8. [Criar o ambiente virtual e instalar as dependências](#8-criar-o-ambiente-virtual-e-instalar-as-dependências)
9. [Criar o arquivo .env com a chave da API](#9-criar-o-arquivo-env-com-a-chave-da-api)
10. [Teste rápido em primeiro plano](#10-teste-rápido-em-primeiro-plano)
11. [Rodar o app como serviço systemd](#11-rodar-o-app-como-serviço-systemd-permanente)
12. [Verificações finais e troubleshooting](#12-verificações-finais-e-troubleshooting)
13. [Próximos passos](#13-próximos-passos)

---

## 1. Criar conta na Oracle Cloud

1. Acesse https://www.oracle.com/cloud/free/ e clique em **Start for free**.
2. Faça o cadastro (vai precisar de cartão de crédito apenas para validação — recursos *Always Free* não são cobrados).
3. Escolha uma **Home Region** próxima (ex.: `São Paulo - sa-saopaulo-1`). **Atenção:** essa escolha é definitiva.
4. Após o cadastro, faça login no console: https://cloud.oracle.com.

---

## 2. Criar a Compute Instance (VM)

1. No menu hambúrguer (☰) → **Compute** → **Instances**.
2. Clique em **Create instance**.
3. Configurações:
   - **Name:** `chatbot-python` (ou qualquer outro).
   - **Compartment:** o padrão (`root` ou o do seu usuário).
   - **Placement:** deixe a *Availability Domain* sugerida.
   - **Image and shape:**
     - Em **Image**: clique em *Edit* e escolha **Canonical Ubuntu 22.04** (Always Free Eligible).
     - Em **Shape**: clique em *Edit* e escolha **VM.Standard.E2.1.Micro** (x86, 1 OCPU, 1 GB RAM — *Always Free*). _Alternativa:_ `VM.Standard.A1.Flex` (ARM, mais potente, também Always Free se ajustado para até 4 OCPU / 24 GB).
   - **Networking:** deixe criar uma nova VCN/subnet **public**.
   - **Add SSH keys:**
     - Selecione **Generate a key pair for me** e clique em **Save Private Key** (vai baixar `ssh-key-xxxx.key`). **Guarde esse arquivo com cuidado** — é a única forma de entrar na VM.
     - _Opção avançada:_ se já tiver um par SSH, escolha **Upload public key** e cole sua chave pública (`~/.ssh/id_rsa.pub`).
   - **Boot volume:** deixe o padrão.
4. Clique em **Create**. Aguarde o status mudar para **Running** (~1 minuto).
5. **Anote o IP público** que aparece na página da instância — vai ser usado nos próximos passos.

> 💡 No seu computador, mova a chave baixada para `~/.ssh/` e ajuste a permissão:
> ```bash
> mkdir -p ~/.ssh
> mv ~/Downloads/ssh-key-*.key ~/.ssh/chatbot-python.key
> chmod 600 ~/.ssh/chatbot-python.key
> ```

---

## 3. Liberar a porta 8501 na Security List (VCN)

Por padrão, a VCN da Oracle só libera a porta 22 (SSH). Precisamos liberar a 8501 (Streamlit).

1. No console: ☰ → **Networking** → **Virtual Cloud Networks**.
2. Clique na VCN criada (algo como `vcn-XXXXXX`).
3. Em **Resources** (menu esquerdo), clique em **Security Lists**.
4. Clique na **Default Security List for vcn-XXXXXX**.
5. Em **Ingress Rules**, clique em **Add Ingress Rules** e preencha:
   - **Stateless:** desmarcado.
   - **Source Type:** *CIDR*.
   - **Source CIDR:** `0.0.0.0/0` (libera para qualquer IP — para escopo restrito, use o seu IP `meu.ip.aqui/32`).
   - **IP Protocol:** *TCP*.
   - **Source Port Range:** *(deixar em branco)*.
   - **Destination Port Range:** `8501`.
   - **Description:** `Streamlit chatbot`.
6. **Add Ingress Rules**.

> ✅ A porta agora está liberada no firewall da nuvem. Falta liberar no firewall do SO da VM (passo 6).

---

## 4. Conectar via SSH

No seu computador (Linux):

```bash
ssh -i ~/.ssh/chatbot-python.key ubuntu@<IP_PUBLICO_DA_VM>
```

> Se aparecer "Are you sure you want to continue connecting?", digite `yes`.
> Se reclamar de permissão da chave: `chmod 600 ~/.ssh/chatbot-python.key`.

Você deve cair no prompt do Ubuntu (`ubuntu@chatbot-python:~$`).

---

## 5. Preparar o sistema operacional (Ubuntu)

Já dentro da VM, atualize e instale o necessário:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-venv python3-pip git curl iptables-persistent
```

> Quando o `iptables-persistent` perguntar se deve salvar as regras atuais, responda **Yes** para ambos (IPv4 e IPv6).

Verifique a versão do Python (precisa ser ≥ 3.10):

```bash
python3 --version
```

---

## 6. Liberar a porta 8501 no firewall do Ubuntu (iptables)

A Oracle entrega o Ubuntu com `iptables` extremamente restritivo (essa é uma pegadinha clássica — a maioria dos tutoriais esquece). Sem esse passo, a Security List não basta.

Veja as regras atuais (note que a porta 22 já tem uma regra `ACCEPT`):

```bash
sudo iptables -L INPUT --line-numbers
```

Adicione a regra para a porta 8501, **antes** da regra final de `REJECT`:

```bash
sudo iptables -I INPUT 6 -p tcp --dport 8501 -j ACCEPT
```

> ⚠️ O número `6` pode variar! Use `sudo iptables -L INPUT --line-numbers` e escolha um número antes da regra `REJECT all -- anywhere anywhere reject-with icmp-host-prohibited`. Se a regra REJECT estiver na linha 6, insira em qualquer posição menor (1–5).

Salve para que persista após reboot:

```bash
sudo netfilter-persistent save
```

Confirme:

```bash
sudo iptables -L INPUT --line-numbers | grep 8501
```

Você deve ver algo como `ACCEPT tcp -- anywhere anywhere tcp dpt:8501`.

---

## 7. Copiar os arquivos do projeto para a VM

> Esta é a parte que **dispensa o GitHub por enquanto**. Vamos enviar os arquivos direto do seu computador para a VM via `scp`.

No **seu computador** (não na VM), saia do SSH (`exit`) e rode:

```bash
cd /home/joellewosiack/Modelos/Outros

scp -i ~/.ssh/chatbot-python.key -r chatbot_python ubuntu@<IP_PUBLICO_DA_VM>:/home/ubuntu/
```

Opções:
- `-i` → chave privada da VM.
- `-r` → recursivo (copia a pasta inteira).
- Destino: `/home/ubuntu/chatbot_python/` na VM.

> 💡 Se já existir um `venv/` na sua pasta local, **não copie ele** — gere um novo na VM. Para evitar copiar, faça antes: `rm -rf chatbot_python/venv` (a sua pasta local `chatbot_python` ainda não tem venv, então está tudo certo).

Volte para a VM via SSH e confirme:

```bash
ssh -i ~/.ssh/chatbot-python.key ubuntu@<IP_PUBLICO_DA_VM>
ls -la chatbot_python/
```

Deve listar `app.py`, `requirements.txt`, `.env`, `.gitignore`, `.streamlit/`, `chatbot.service`, `README.md`, `DEPLOY.md`.

---

## 8. Criar o ambiente virtual e instalar as dependências

Na VM:

```bash
cd ~/chatbot_python
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

A instalação leva ~1 minuto. Ao final, `pip list` deve mostrar `streamlit`, `chatlas`, `openai`, `python-dotenv`.

---

## 9. Criar o arquivo `.env` com a chave da API

O `scp` já copiou o `.env` local — confirme se a chave está correta:

```bash
cat ~/chatbot_python/.env
```

Deve conter:

```
NVIDIA_API_KEY=nvapi-...
```

Se não copiou (porque o `.gitignore` local impediu, por exemplo), crie manualmente:

```bash
nano ~/chatbot_python/.env
# Cole: NVIDIA_API_KEY=nvapi-...
# Salve: Ctrl+O, Enter, Ctrl+X
```

Restrinja a permissão (boa prática de segurança):

```bash
chmod 600 ~/chatbot_python/.env
```

---

## 10. Teste rápido em primeiro plano

Antes de subir como serviço, valide que está tudo OK:

```bash
cd ~/chatbot_python
source venv/bin/activate
streamlit run app.py
```

Você deve ver:

```
You can now view your Streamlit app in your browser.
URL: http://0.0.0.0:8501
```

No **seu navegador local**, acesse:

```
http://<IP_PUBLICO_DA_VM>:8501
```

Se o chatbot abrir e responder corretamente a uma pergunta de teste, **a publicação está funcionando!** 🎉

Pressione `Ctrl+C` na VM para parar o teste e parta para o systemd.

---

## 11. Rodar o app como serviço systemd (permanente)

Rodar via `streamlit run` direto no SSH é frágil — basta a sessão cair e o app morre. Vamos transformar em **serviço do sistema**, que reinicia sozinho em caso de falha e sobe automaticamente após reboot.

O projeto já vem com o arquivo `chatbot.service` pronto. Instale:

```bash
sudo cp ~/chatbot_python/chatbot.service /etc/systemd/system/chatbot.service
sudo systemctl daemon-reload
sudo systemctl enable chatbot
sudo systemctl start chatbot
```

Verifique o status:

```bash
sudo systemctl status chatbot
```

Você deve ver `Active: active (running)` em verde.

Veja os logs em tempo real:

```bash
tail -f ~/chatbot_python/app.log
```

ou via journalctl:

```bash
sudo journalctl -u chatbot -f
```

Pronto — o chatbot agora está rodando como serviço gerenciado pelo sistema. Mesmo que você desligue o SSH, ele continua no ar.

### Comandos úteis do systemd

```bash
sudo systemctl status chatbot     # status atual
sudo systemctl restart chatbot    # reiniciar (após mudanças no código)
sudo systemctl stop chatbot       # parar
sudo systemctl start chatbot      # iniciar
sudo systemctl disable chatbot    # desabilitar boot automático
```

---

## 12. Verificações finais e troubleshooting

### ✅ Checklist

- [ ] Status da VM no console da Oracle = **Running**
- [ ] Security List da VCN tem ingress TCP 8501 = **0.0.0.0/0**
- [ ] `sudo iptables -L INPUT | grep 8501` retorna `ACCEPT`
- [ ] `sudo systemctl status chatbot` = `active (running)`
- [ ] `curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8501` (na VM) = `200`
- [ ] No navegador local: `http://<IP_PUBLICO>:8501` carrega o chatbot

### 🐛 Não abre no navegador

1. **Confirme dentro da VM:** `curl -v http://localhost:8501` — se não responder, o app não subiu. Veja `sudo systemctl status chatbot` e o log.
2. **Confirme firewall do SO:** `sudo iptables -L INPUT --line-numbers` — a regra para 8501 está antes da REJECT?
3. **Confirme Security List:** está com `0.0.0.0/0` na porta 8501?
4. **Confirme o IP:** está usando o **Public IP** (e não o Private)?

### 🐛 Erro 404 ao enviar mensagem

Provável uso da classe errada do `chatlas` (`ChatOpenAI` em vez de `ChatOpenAICompletions`). O `app.py` deste projeto já usa a classe correta.

### 🐛 Service não inicia

Veja o log detalhado:

```bash
sudo journalctl -u chatbot -n 50 --no-pager
```

Pontos comuns:
- Caminho errado no `chatbot.service` (verifique `WorkingDirectory` e `ExecStart`).
- Falta de permissão no `.env`.
- Faltou `pip install` no `venv/`.

---

## 13. Próximos passos

Com a aplicação validada em produção, agora é o momento de publicar no **GitHub**:

1. No seu computador, dentro de `chatbot_python/`, inicializar o git:
   ```bash
   cd /home/joellewosiack/Modelos/Outros/chatbot_python
   git init
   git add .
   git status   # confirme que .env NÃO está listado
   git commit -m "Initial commit: chatbot tutor de Python (Streamlit + NVIDIA Llama 3.3)"
   ```
2. Criar um repositório novo no GitHub (web) e seguir as instruções de `git remote add origin ...` + `git push -u origin main`.
3. Atualizar o `README.md` deste projeto com o link real do repositório e o IP público da VM.
4. (Opcional, mais elegante) Trocar o método de deploy na VM para `git clone` em vez de `scp`:
   ```bash
   cd ~
   rm -rf chatbot_python
   git clone https://github.com/<seu-usuario>/<seu-repo>.git chatbot_python
   cd chatbot_python
   python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt
   nano .env   # recriar com a chave
   sudo systemctl restart chatbot
   ```

A partir daí, qualquer alteração local vira `git push` + (na VM) `git pull` + `sudo systemctl restart chatbot`.
