# =============================================================================
# ask.py — Rota POST /ask
#
# Define o endpoint principal da API que recebe a pergunta do usuário
# e retorna a resposta gerada pelo pipeline RAG.
# =============================================================================

import logging
from fastapi import APIRouter, HTTPException, Request

from app.core.config import get_settings
from app.core.security import limiter
from app.models.schemas import AskRequest, AskResponse

logger = logging.getLogger(__name__)
settings = get_settings()

# APIRouter permite organizar rotas em módulos separados
# e depois registrá-las no app principal (main.py)
router = APIRouter()


@router.post(
    "/ask",
    response_model=AskResponse,
    summary="Fazer uma pergunta",
    description=(
        "Recebe uma pergunta em texto livre e retorna uma resposta "
        "fundamentada nos documentos indexados via pipeline RAG."
    ),
    tags=["RAG"],
)
@limiter.limit(settings.RATE_LIMIT)
async def ask_question(request: Request, body: AskRequest) -> AskResponse:
    """
    Endpoint principal: POST /ask

    Fluxo:
    1. Pydantic valida automaticamente o body (tamanho, formato)
    2. Rate limiter verifica se o IP não excedeu o limite de requisições
    3. Sanitiza a pergunta (strip de espaços extras)
    4. Delega ao RAGService para busca + geração
    5. Retorna a resposta no formato JSON padronizado

    Erros possíveis:
    - 400: Pergunta vazia após sanitização
    - 429: Rate limit excedido
    - 500: Erro interno (detalhes ocultados por segurança)
    """
    # ── Sanitização do input ──────────────────────────────────────────────────
    # Remove espaços no início e fim (usuário pode enviar " " que passaria no Pydantic)
    sanitized_question = body.question.strip()

    if not sanitized_question:
        # Retorna 400 com mensagem clara (não expõe stack trace)
        raise HTTPException(
            status_code=400,
            detail="A pergunta não pode ser composta apenas de espaços em branco.",
        )

    # ── Processamento RAG ─────────────────────────────────────────────────────
    try:
        # Obtém o RAGService inicializado no startup (armazenado no estado da app)
        rag_service = request.app.state.rag_service
        answer = rag_service.answer(sanitized_question)
        return AskResponse(answer=answer)

    except Exception as exc:
        # IMPORTANTE: nunca retorna detalhes técnicos da exceção para o cliente
        # Isso previne vazamento de informações de configuração/stack
        logger.error("Erro ao processar pergunta: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao processar a pergunta. Tente novamente.",
        ) from exc
