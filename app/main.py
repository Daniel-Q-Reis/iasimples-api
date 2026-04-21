# =============================================================================
# main.py — Entrypoint da aplicação FastAPI
#
# Responsabilidades:
# 1. Criar e configurar a instância do FastAPI
# 2. Registrar middlewares (CORS, Rate Limiting)
# 3. Inicializar recursos no startup (documentos, embeddings, índice FAISS)
# 4. Registrar as rotas da API
# =============================================================================

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.core.config import get_settings
from app.core.security import limiter
from app.api.routes import ask
from app.services.document_loader import load_and_chunk_all_documents
from app.services.vector_store import VectorStore
from app.services.rag_service import RAGService

# Configuração de logging com nível INFO para rastrear eventos importantes
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)
settings = get_settings()


# =============================================================================
# Lifespan — Gerencia o ciclo de vida da aplicação (startup e shutdown)
#
# O lifespan substitui os eventos @app.on_event("startup") / "shutdown"
# que foram depreciados no FastAPI moderno. É mais elegante e garante
# que o shutdown sempre será chamado mesmo em caso de erro no startup.
# =============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Inicializa todos os recursos necessários antes de aceitar requisições
    e os libera adequadamente quando a API é encerrada.

    Recurso inicializado:
    - Carrega e chunka os documentos do diretório configurado
    - Gera embeddings para todos os chunks (via sentence-transformers)
    - Constrói o índice FAISS para busca semântica
    - Inicializa o RAGService com o índice pronto
    """
    logger.info("=== Iniciando iasimples-api ===")

    # ── Startup: carrega e indexa documentos ─────────────────────────────────
    logger.info("Carregando e indexando documentos do diretório: %s", settings.DOCUMENTS_DIR)

    chunks = load_and_chunk_all_documents()
    logger.info("Chunks disponíveis para indexação: %d", len(chunks))

    vector_store = VectorStore()
    vector_store.build_index(chunks)

    rag_service = RAGService(vector_store=vector_store)

    # Armazena o RAGService no estado da aplicação para uso nas rotas
    # (evita variáveis globais — estado local ao app é mais seguro e testável)
    app.state.rag_service = rag_service

    logger.info("=== API pronta para receber requisições ===")

    # ── Yield: mantém a API rodando ──────────────────────────────────────────
    yield

    # ── Shutdown: libera recursos ────────────────────────────────────────────
    logger.info("=== Encerrando iasimples-api ===")
    # Limpa o estado (boa prática, especialmente em testes)
    del app.state.rag_service


# =============================================================================
# Instância principal do FastAPI
# As configurações aqui também alimentam o Swagger UI automático em /docs
# =============================================================================
app = FastAPI(
    title="iasimples-api",
    description=(
        "Mini Assistente Inteligente com RAG — "
        "Responde perguntas baseadas em documentos usando Azure OpenAI."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",      # Swagger UI interativo
    redoc_url="/redoc",    # Documentação alternativa ReDoc
)

# =============================================================================
# Rate Limiting — Proteção contra abuso da API
# O limiter precisa ser registrado no app.state para o slowapi funcionar
# =============================================================================
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# =============================================================================
# CORS — Cross-Origin Resource Sharing
# Permite que frontends em outros domínios consumam a API.
# Em produção, restrinja allow_origins para domínios específicos.
# =============================================================================
app.add_middleware(
    CORSMiddleware,
    # Lê as origens permitidas do .env (separadas por vírgula)
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],  # Limita aos métodos necessários
    allow_headers=["Content-Type", "Accept"],
)

# =============================================================================
# Rotas — Registra todos os endpoints da API
# =============================================================================
app.include_router(ask.router)


@app.get(
    "/health",
    summary="Health check",
    description="Verifica se a API está funcionando. Usado pelo Docker health check.",
    tags=["Infraestrutura"],
)
async def health_check():
    """
    Endpoint simples de verificação de saúde.
    Retorna 200 OK se a API estiver rodando normalmente.
    Usado pelo docker-compose para monitorar o container.
    """
    return {"status": "healthy", "service": "iasimples-api", "version": "1.0.0"}
