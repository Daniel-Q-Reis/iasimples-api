# ✅ Task List — iasimples-api

## 🏗️ Infraestrutura e Setup

- [x] Criar `.gitignore` (Python, Docker, .env, IDEs)
- [x] Criar `.env` com variáveis reais (gitignored)
- [x] Criar `.env.example` com template público
- [x] Criar `requirements.txt` com versões fixadas
- [x] Criar `Dockerfile` (Python 3.12-slim, Linux, modelo pré-baixado)
- [x] Criar `docker-compose.yml` (hot-reload, health check, env_file)
- [x] Criar `Makefile` (make up, make test, make ask, make logs...)

## 📁 Estrutura da Aplicação

- [x] Criar `app/__init__.py`
- [x] Criar `app/core/__init__.py`
- [x] Criar `app/models/__init__.py`
- [x] Criar `app/services/__init__.py`
- [x] Criar `app/api/__init__.py`
- [x] Criar `app/api/routes/__init__.py`

## ⚙️ Módulos Core

- [x] `app/core/config.py` — pydantic-settings, zero hardcoded
- [x] `app/core/security.py` — global rate limiter (slowapi)

## 📦 Modelos Pydantic

- [x] `app/models/schemas.py` — AskRequest, AskResponse com validações

## 🔧 Serviços RAG

- [x] `app/services/document_loader.py` — leitura TXT/PDF, chunking com overlap
- [x] `app/services/vector_store.py` — embeddings multilíngues + FAISS
- [x] `app/services/rag_service.py` — orquestrador RAG + Azure OpenAI

## 🌐 API

- [x] `app/api/routes/ask.py` — POST /ask com rate limiting e sanitização
- [x] `app/main.py` — FastAPI, lifespan, CORS, health check

## 📄 Documentos de Teste

- [x] `documents/politica_reembolso.txt`
- [x] `documents/regras_contrato.txt`
- [x] `documents/faq_interno.txt`

## 🧪 Testes

- [x] `tests/conftest.py` — fixtures com mocks (sem chamadas externas)
- [x] `tests/test_api.py` — testes de integração dos endpoints
- [x] `tests/test_rag.py` — testes unitários do pipeline RAG
- [ ] Rodar `make test` e confirmar todos os testes passando

## 📋 Metas do Desafio

### Parte 1 — API
- [x] `POST /ask` — endpoint funcional com entrada `{"question": ""}` e saída `{"answer": ""}`
- [x] Leitura de documentos .txt e .pdf
- [x] Pipeline RAG completo (embed → search → generate)

### Parte 2 — Testes das Perguntas
#### 🟠 Cruzando informações
- [ ] "Posso pedir reembolso após cancelar o contrato?" → Sim, até 15 dias após cancelamento
- [ ] "Qual o prazo de reembolso e como faço a solicitação?" → 5-10 dias úteis, por e-mail
- [ ] "O suporte pode resolver pedidos de reembolso?" → Abre chamado, financeiro aprova

#### 🔴 Fora do contexto
- [ ] "Qual é o endereço da empresa?" → Informação não disponível nos documentos
- [ ] "Quem é o CEO da empresa?" → Informação não disponível nos documentos
- [ ] "Existe aplicativo mobile?" → Informação não disponível nos documentos

#### 🧠 Ambíguas
- [ ] "Quanto tempo demora?" → Interpreta como prazo de reembolso (5-10 dias úteis)
- [ ] "Posso cancelar?" → Sim, com ou sem aviso prévio (impacta multa)
- [ ] "Isso tem custo?" → Cancellamento com aviso: gratuito. Sem aviso: multa 20%

### Parte 3 — Explicação Técnica
- [x] Como implementei a busca nos documentos (no implementation_plan.md)
- [x] Como melhoraria para muitos documentos (no implementation_plan.md)

## 📦 Entrega
- [x] Código da API completo
- [x] README com instruções para rodar
- [ ] Respostas documentadas (executar API e capturar outputs)
- [x] `implementation_plan.md` na raiz

## 🔒 Segurança
- [x] Zero variáveis hardcoded no código
- [x] `.env` no `.gitignore`
- [x] Rate limiting por IP
- [x] Sanitização de input (strip + validação Pydantic)
- [x] Stack trace nunca exposto nas respostas de erro (HTTP 500 genérico)
- [x] CORS configurável via `.env`
- [x] Sem dados sensíveis nos logs
