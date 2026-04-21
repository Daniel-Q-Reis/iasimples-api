# =============================================================================
# Makefile — iasimples-api
# Atalhos para os comandos Docker mais usados no projeto.
# Uso: make <target>   ou   make ask Q="Sua pergunta aqui"
# =============================================================================

.PHONY: up down logs test build shell ask restart

## Constroi a imagem e sobe o container em background
up:
docker compose up -d --build

## Derruba os containers e remove volumes nomeados
down:
docker compose down

## Mostra os logs em tempo real (Ctrl+C para sair)
logs:
docker compose logs -f api

## Reconstroi a imagem sem usar cache (util apos mudar requirements)
build:
docker compose build --no-cache

## Reinicia o container sem reconstruir
restart:
docker compose restart api

## Abre um shell Bash dentro do container da API
shell:
docker compose exec api bash

## Roda os testes dentro do container
test:
docker compose exec api pytest tests/ -v --tb=short

## Faz uma pergunta para a API via curl
## Uso: make ask Q="Posso pedir reembolso apos cancelar o contrato?"
ask:
curl -s -X POST http://localhost:8000/ask \
-H "Content-Type: application/json" \
-d "{\"question\": \"$(Q)\"}" | python -m json.tool

## Mostra o status atual do container
status:
docker compose ps
