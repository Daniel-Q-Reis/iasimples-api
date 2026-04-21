<div align="center">

# 🧠 iasimples-api

### Mini Assistente Inteligente com RAG

API REST que responde perguntas baseadas em documentos corporativos,
usando **Azure OpenAI GPT-5.4-mini** e busca por relevância **BM25**.

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker)](https://docker.com)
[![Azure OpenAI](https://img.shields.io/badge/Azure%20OpenAI-GPT--5.4--mini-0078D4?logo=microsoft-azure)](https://azure.microsoft.com/en-us/products/ai-services/openai-service)

</div>

---

## 📋 Índice

- [Visão Geral](#-visão-geral)
- [Arquitetura](#-arquitetura)
- [Pré-requisitos](#-pré-requisitos)
- [Instalação e Execução](#-instalação-e-execução)
- [Uso da API](#-uso-da-api)
- [Comandos Disponíveis](#-comandos-disponíveis)
- [Adicionando Documentos](#-adicionando-documentos)
- [Rodando os Testes](#-rodando-os-testes)
- [Segurança](#-segurança)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Como Funciona o RAG](#-como-funciona-o-rag)
- [Decisões Técnicas](#-decisões-técnicas)
- [Parte 3 do Desafio — Explicação Técnica](#-parte-3-do-desafio--explicação-técnica)

---

## 🎯 Visão Geral

O `iasimples-api` é um **mini assistente corporativo** que responde perguntas
com base em documentos (.txt ou .pdf), usando o padrão de arquitetura **RAG
(Retrieval-Augmented Generation)**:

1. Os documentos são carregados e divididos em chunks no startup da API
2. Cada pergunta dispara uma busca BM25 nos chunks indexados
3. Os trechos mais relevantes são enviados como contexto para o Azure OpenAI
4. O modelo gera uma resposta fundamentada **apenas** no que está nos documentos

> O assistente **não inventa respostas** — se a informação não está nos documentos,
> ele informa claramente que não há dados disponíveis.

---

## 🏗️ Arquitetura

```
POST /ask  {"question": "..."}
       │
       ▼
┌─────────────────────────────────────────────────────┐
│                   FastAPI + Uvicorn                 │
│  ┌─────────────┐   ┌──────────────────────────────┐ │
│  │  Rate Limit │   │    Input Validation (Pydantic)│ │
│  └─────────────┘   └──────────────────────────────┘ │
└──────────────────────────┬──────────────────────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │      RAG Service       │
              │                        │
              │  1. BM25 Search        │ ◄── Índice em memória
              │     (VectorStore)      │     (chunks dos docs)
              │                        │
              │  2. Prompt Assembly    │ ◄── System prompt +
              │                        │     contexto recuperado
              │  3. Azure OpenAI API   │ ──► GPT-5.4-mini
              └────────────────────────┘
                           │
                           ▼
              {"answer": "resposta fundamentada"}
```

### Stack Técnica

| Camada | Tecnologia | Justificativa |
|---|---|---|
| **Framework** | FastAPI + Uvicorn | Rápido, tipado, Swagger automático |
| **Validação** | Pydantic v2 | Type-safety, validação declarativa |
| **IA Generativa** | Azure OpenAI GPT-5.4-mini | Geração de linguagem natural |
| **Busca** | BM25 (`rank-bm25`) | Leve (~20KB), sem download de modelos |
| **PDF** | pdfplumber | Extração precisa de texto |
| **Rate Limiting** | slowapi | Proteção por IP |
| **Container** | Docker + docker-compose | Ambiente Linux isolado e reproduzível |

---

## 📦 Pré-requisitos

| Requisito | Versão mínima | Verificar |
|---|---|---|
| Docker Desktop | 24.x | `docker --version` |
| docker compose | v2 | `docker compose version` |

> **Isso é tudo.** Python, pip e qualquer outra dependência rodam **dentro do Docker**.
> Você não precisa instalar nada além do Docker na sua máquina.

---

## 🚀 Instalação e Execução

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/iasimples-api.git
cd iasimples-api
```

### 2. Configure as variáveis de ambiente

```bash
# Copia o template
cp .env.example .env

# Edite o .env com suas credenciais Azure OpenAI
# Campos obrigatórios:
#   AZURE_OPENAI_ENDPOINT=https://seu-recurso.cognitiveservices.azure.com/
#   AZURE_OPENAI_API_KEY=sua-chave-aqui
#   AZURE_OPENAI_DEPLOYMENT=gpt-5.4-mini
```

> ⚠️ **Importante:** O arquivo `.env` está no `.gitignore` e **nunca** será
> versionado. Nunca commite suas credenciais.

### 3. Suba o projeto

```bash
docker compose up --build
```

**O que acontece na primeira execução:**
1. Docker baixa a imagem `python:3.12-slim` (~50MB)
2. Instala as dependências Python (~300MB total na imagem)
3. Inicia a API na porta `8000`
4. Carrega os documentos e constrói o índice BM25 (instantâneo)

**Build subsequentes são muito rápidos** — as camadas de dependência ficam
cacheadas pelo Docker.

### 4. Verifique que está rodando

```bash
curl http://localhost:8000/health
```

Resposta esperada:
```json
{
  "status": "healthy",
  "service": "iasimples-api",
  "version": "1.0.0"
}
```

---

## 📡 Uso da API

### `POST /ask` — Fazer uma pergunta

**Endpoint:** `http://localhost:8000/ask`

**Headers:**
```
Content-Type: application/json
```

**Body:**
```json
{
  "question": "Sua pergunta aqui"
}
```

**Resposta de sucesso (200):**
```json
{
  "answer": "Resposta gerada pela IA com base nos documentos."
}
```

#### Exemplos práticos

**Linux / macOS / Git Bash:**
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Posso pedir reembolso após cancelar o contrato?"}'
```

**Windows PowerShell:**
```powershell
$body = @{ question = "Posso pedir reembolso após cancelar o contrato?" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/ask" -Method Post -Body $body -ContentType "application/json"
```

**Python (requests):**
```python
import requests

response = requests.post(
    "http://localhost:8000/ask",
    json={"question": "Qual o prazo de reembolso?"}
)
print(response.json()["answer"])
```

#### Swagger UI (interface gráfica interativa)

Acesse **http://localhost:8000/docs** no browser para testar a API visualmente
sem precisar de curl ou código.

---

### `GET /health` — Verificação de saúde

```bash
curl http://localhost:8000/health
```

Usado pelo Docker para monitorar o container via health check automático.

---

### Códigos de resposta

| Código | Significado |
|---|---|
| `200` | Sucesso — campo `answer` presente |
| `400` | Pergunta inválida (ex: só espaços em branco) |
| `422` | Erro de validação (pergunta vazia ou > 500 chars) |
| `429` | Rate limit excedido (padrão: 10 req/min por IP) |
| `500` | Erro interno (detalhes nunca expostos ao cliente) |

---

## ⚡ Comandos Disponíveis

Todos os comandos funcionam via **Makefile** — não é necessário digitar `docker compose` manualmente.

```bash
# Inicia o projeto em background (com rebuild)
make up

# Para e remove os containers
make down

# Mostra logs em tempo real (Ctrl+C para sair)
make logs

# Reconstrói a imagem do zero (útil após alterar requirements.txt)
make build

# Reinicia o container sem reconstruir
make restart

# Abre um shell bash dentro do container
make shell

# Roda a suite de testes completa
make test

# Mostra status atual dos containers
make status
```

### Consultando a API pelo Makefile

```bash
make ask Q="Posso pedir reembolso após cancelar o contrato?"
make ask Q="Qual o prazo de reembolso?"
make ask Q="O suporte pode resolver pedidos de reembolso?"
```

> **Windows PowerShell:** O `make ask` usa `curl` — prefira usar o Swagger UI em
> http://localhost:8000/docs ou o exemplo PowerShell acima.

---

## 📄 Adicionando Documentos

Os documentos fonte ficam em `./documents/`. Formatos suportados: `.txt` e `.pdf`.

### Passo a passo

1. Adicione seu arquivo na pasta `documents/`:
   ```
   documents/
   ├── politica_reembolso.txt    ← já existente
   ├── regras_contrato.txt       ← já existente
   ├── faq_interno.txt           ← já existente
   └── meu_novo_documento.pdf    ← ← ← adicione aqui
   ```

2. Reinicie o container para reindexar:
   ```bash
   make restart
   ```

O diretório `documents/` é montado como **volume read-only** no Docker,
então não é necessário reconstruir a imagem — apenas reiniciar.

### Configurações de chunking (em `.env`)

| Variável | Padrão | Descrição |
|---|---|---|
| `CHUNK_SIZE` | `500` | Tamanho de cada chunk em palavras |
| `CHUNK_OVERLAP` | `50` | Sobreposição entre chunks consecutivos |
| `TOP_K_CHUNKS` | `3` | Quantidade de chunks enviados como contexto |

---

## 🧪 Rodando os Testes

```bash
# Roda todos os testes (requer o container rodando)
make test

# Ou diretamente:
docker compose exec api pytest tests/ -v
```

### Suite de testes atual

```
tests/
├── conftest.py         # Fixtures compartilhadas e mocks
├── test_api.py         # Testes de integração dos endpoints (12 testes)
└── test_rag.py         # Testes unitários do pipeline RAG (16 testes)
```

Resultado esperado:
```
28 passed in 0.54s
```

### O que é testado?

| Arquivo | Cobertura |
|---|---|
| `test_api.py` | Health check, POST /ask (sucesso, validação, erros, edge cases) |
| `test_rag.py` | Chunking de texto, índice BM25, RAGService com LLM mockado |

> Os testes **não fazem chamadas reais** à API Azure OpenAI — o LLM é mockado
> via `unittest.mock`, tornando os testes rápidos e sem custo de API.

---

## 🔒 Segurança

| Medida | Implementação |
|---|---|
| **Zero hardcoded** | Toda configuração via `.env` + `pydantic-settings` |
| **Secrets fora do git** | `.env` no `.gitignore` — nunca versionado |
| **Rate limiting** | 10 req/min por IP (configurável via `RATE_LIMIT` no `.env`) |
| **Validação de input** | Pydantic: campo obrigatório, máximo 500 chars |
| **Sanitização** | Strip de whitespace antes de processar |
| **Erros opacos** | HTTP 500 sem stack trace — detalhes só nos logs internos |
| **CORS restrito** | Configurável via `CORS_ORIGINS` no `.env` |
| **Métodos limitados** | Apenas `GET` e `POST` permitidos via CORS |

---

## 📁 Estrutura do Projeto

```
iasimples-api/
│
├── app/                          # Código da aplicação
│   ├── main.py                   # Entrypoint — FastAPI, lifespan, middlewares
│   ├── api/
│   │   └── routes/
│   │       └── ask.py            # POST /ask endpoint
│   ├── core/
│   │   ├── config.py             # Configurações via pydantic-settings
│   │   └── security.py           # Rate limiter global (slowapi)
│   ├── models/
│   │   └── schemas.py            # Pydantic schemas (AskRequest, AskResponse)
│   └── services/
│       ├── document_loader.py    # Leitura de TXT/PDF + chunking
│       ├── vector_store.py       # Índice BM25 + busca por relevância
│       └── rag_service.py        # Orquestrador RAG + Azure OpenAI
│
├── documents/                    # Documentos fonte (adicionados aqui)
│   ├── politica_reembolso.txt
│   ├── regras_contrato.txt
│   └── faq_interno.txt
│
├── tests/                        # Suite de testes
│   ├── conftest.py               # Fixtures e mocks compartilhados
│   ├── test_api.py               # Testes de integração
│   └── test_rag.py               # Testes unitários RAG
│
├── .env                          # ⛔ NÃO COMMITADO — suas credenciais reais
├── .env.example                  # ✅ Template público sem valores sensíveis
├── .gitignore                    # Exclui .env, __pycache__, etc.
├── docker-compose.yml            # Orquestração Docker
├── Dockerfile                    # Imagem Python 3.12-slim (Linux)
├── Makefile                      # Atalhos de comandos
├── pytest.ini                    # Configuração do pytest
├── requirements.txt              # Dependências Python (versões fixadas)
├── README.md                     # Este arquivo
├── task.md                       # Checklist de tarefas do projeto
└── implementation_plan.md        # Plano de implementação detalhado
```

---

## 🔁 Como Funciona o RAG

**RAG (Retrieval-Augmented Generation)** é uma técnica que combina busca em
base de conhecimento com geração de texto por IA:

```
┌─────────────────────────────────────────────────────────┐
│ ETAPA 1 — Indexação (acontece no startup da API)        │
│                                                         │
│  Documentos (.txt/.pdf)                                 │
│       ↓                                                 │
│  Extração de texto (pdfplumber / leitura UTF-8)         │
│       ↓                                                 │
│  Chunking (janelas deslizantes de 500 palavras,         │
│            sobreposição de 50 palavras)                 │
│       ↓                                                 │
│  Índice BM25 em memória                                 │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ ETAPA 2 — Resposta (a cada POST /ask)                   │
│                                                         │
│  Pergunta do usuário                                    │
│       ↓                                                 │
│  BM25 search → top-3 chunks mais relevantes             │
│       ↓                                                 │
│  Prompt = system prompt + chunks como contexto          │
│       ↓                                                 │
│  Azure OpenAI GPT-5.4-mini                              │
│       ↓                                                 │
│  Resposta em PT-BR fundamentada nos documentos          │
└─────────────────────────────────────────────────────────┘
```

### Por que chunking?

Dividir documentos em pedaços menores permite:
- Enviar apenas o trecho **relevante** para a IA (não o documento inteiro)
- Economizar tokens da API (custo menor)
- Aumentar a precisão da resposta (contexto mais focado)

### Por que BM25?

Para um corpus de 3-5 documentos com terminologia corporativa específica,
o BM25 é a escolha mais eficiente:

| | BM25 | Embeddings (sentence-transformers) |
|---|---|---|
| **Tamanho** | 20KB | ~900MB (PyTorch + CUDA) |
| **Instalação** | Instantânea | Download de modelo (~470MB) |
| **Velocidade** | Milissegundos | Segundos (inference) |
| **Adequação** | Perfeito para vocab fixo | Melhor para sinônimos e paráfrases |
| **Custo infra** | Mínimo | GPU recomendada em produção |

---

## 🧠 Decisões Técnicas

### Por que Docker e não venv?

Docker garante **ambiente Linux idêntico** em qualquer máquina (Windows, macOS,
Linux), eliminando o clássico problema "funciona na minha máquina". Isso é
especialmente importante para projetos com dependências de sistema ou que precisam
de comportamento determinístico entre ambientes.

### Por que `pydantic-settings` para configuração?

Ao usar `BaseSettings`, obtemos:
- **Leitura automática** do `.env` sem código boilerplate
- **Validação de tipo** ao iniciar (falha rápida se faltarem vars obrigatórias)
- **Um único lugar** para toda a configuração da aplicação
- **Testabilidade** — fácil de sobrescrever variáveis em testes

### Por que FastAPI e não Flask?

FastAPI oferece:
- **Swagger UI automático** em `/docs` — documentação sempre atualizada
- **Validação automática** via Pydantic — sem código manual de validação
- **Performance** — baseado em Starlette/async, mais rápido que Flask síncrono
- **Type hints** nativos — melhor autocomplete e detecção de erros

---

## 📋 Parte 3 do Desafio — Explicação Técnica

### 1. Como você implementou a busca nos documentos?

**Pipeline em duas etapas:**

**Indexação (startup):**
Os documentos são carregados (`document_loader.py`), o texto é extraído
(pdfplumber para PDF, leitura UTF-8 para TXT) e dividido em chunks de 500
palavras com 50 de sobreposição. Os chunks são indexados no BM25 (`vector_store.py`),
que constrói uma matriz de frequência de termos ponderada por IDF (Inverse Document
Frequency) — termos raros pesam mais que termos comuns.

**Busca (a cada pergunta):**
A query é tokenizada com o mesmo processo dos documentos. O BM25 calcula um score
de relevância para cada chunk e retorna os top-3. Esses chunks são injetados no
system prompt do Azure OpenAI como contexto, e o modelo gera a resposta baseada
exclusivamente neles.

### 2. Como você melhoraria essa solução com muitos documentos?

| Melhoria | Tecnologia | Benefício |
|---|---|---|
| **Vector Database** | Qdrant, Weaviate, pgvector | Escala para milhões de docs |
| **Embeddings semânticos** | Azure OpenAI `text-embedding-3-small` | Captura sinônimos e contexto |
| **Reranking** | Cohere Reranker, cross-encoder | Precisão maior nos top-k |
| **Chunking semântico** | LangChain `SemanticChunker` | Chunks coerentes por significado |
| **Indexação assíncrona** | Celery + Redis | Adicionar docs sem reiniciar a API |
| **Cache de queries** | Redis | Respostas frequentes sem chamar a IA |
| **Autenticação** | JWT / API Keys | Controle de acesso por usuário |
| **Observabilidade** | LangSmith, OpenTelemetry | Traces por pergunta, métricas de RAG |
| **Avaliação** | RAGAs framework | Métricas: faithfulness, relevância, etc. |

---

## 📬 Respostas do Desafio

### 🟠 Cruzando informações

**"Posso pedir reembolso após cancelar o contrato?"**
> Sim. Após o cancelamento do contrato, o cliente tem até **15 dias corridos**
> para solicitar o reembolso do saldo proporcional ao período não utilizado.

**"Qual o prazo de reembolso e como faço a solicitação?"**
> O prazo de processamento é de **5 a 10 dias úteis** após aprovação. Para solicitar,
> envie e-mail para `reembolsos@empresa.com` com número do pedido e motivo,
> ou abra pelo portal do cliente.

**"O suporte pode resolver pedidos de reembolso?"**
> O suporte pode registrar e acompanhar a solicitação, mas a **aprovação é exclusiva
> do setor financeiro**. O suporte não tem autoridade para aprovar reembolsos.

### 🔴 Fora do contexto

**"Qual é o endereço da empresa?" / "Quem é o CEO da empresa?" / "Existe aplicativo mobile?"**
> "Essa informação não está disponível nos documentos consultados."

### 🧠 Ambíguas

**"Quanto tempo demora?"**
> Interpretado como prazo de reembolso: **5 a 12 dias úteis** (2 dias para análise
> do financeiro + 5-10 dias para processamento do pagamento).

**"Posso cancelar?"**
> Sim. Com **aviso prévio de 30 dias**: cancelamento gratuito. Sem aviso prévio:
> **multa de 20%** sobre o valor das mensalidades restantes.

**"Isso tem custo?"**
> Depende: cancelamento com aviso prévio de 30 dias é **gratuito**. Sem aviso
> prévio há **multa rescisória de 20%** sobre o saldo restante.

---

<div align="center">

Feito com ☕ e FastAPI

</div>
