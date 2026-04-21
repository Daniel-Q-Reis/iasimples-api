# =============================================================================
# conftest.py — Fixtures compartilhadas para todos os testes
#
# O conftest.py é carregado automaticamente pelo pytest antes de qualquer teste.
# Aqui definimos fixtures reutilizáveis e configuramos o ambiente de testes
# para não depender de APIs externas (Azure OpenAI, etc.).
# =============================================================================

import os
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

# ─────────────────────────────────────────────────────────────────────────────
# Variáveis de ambiente mínimas para os testes
# Precisam ser definidas ANTES de importar qualquer módulo da app,
# pois pydantic-settings lê o ambiente na importação.
# ─────────────────────────────────────────────────────────────────────────────
os.environ.setdefault("AZURE_OPENAI_ENDPOINT", "https://test.example.com/")
os.environ.setdefault("AZURE_OPENAI_API_KEY", "test-key-nao-real")
os.environ.setdefault("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
os.environ.setdefault("AZURE_OPENAI_DEPLOYMENT", "gpt-5.4-mini")
os.environ.setdefault("DOCUMENTS_DIR", "documents")


@pytest.fixture(scope="session")
def mock_rag_service():
    """
    Fixture que retorna um mock do RAGService.
    Scope 'session' = criado uma vez e reutilizado em todos os testes.
    Evita chamadas reais à API Azure OpenAI durante os testes.
    """
    mock = MagicMock()
    # Resposta padrão simulada para qualquer pergunta
    mock.answer.return_value = "Resposta simulada para teste."
    return mock


@pytest.fixture(scope="session")
def client(mock_rag_service):
    """
    Fixture que cria um TestClient com o RAGService mockado.

    O patch no lifespan impede que:
    - Os documentos sejam carregados do disco
    - Os embeddings sejam gerados (sentence-transformers)
    - O índice FAISS seja construído
    - Chamadas reais ao Azure OpenAI sejam feitas

    Tudo isso torna os testes rápidos e não-dependentes de infraestrutura.
    """
    with patch("app.main.load_and_chunk_all_documents") as mock_load, \
         patch("app.main.VectorStore") as MockVectorStore, \
         patch("app.main.RAGService") as MockRAGService:

        # Simula retorno de chunks carregados
        mock_load.return_value = [
            {"content": "O prazo de reembolso é de 30 dias.", "source": "test.txt", "chunk_index": 0}
        ]

        # Garante que o RAGService mock é usado nas rotas
        MockRAGService.return_value = mock_rag_service

        # Importa o app após os patches estarem ativos
        from app.main import app

        with TestClient(app) as test_client:
            # Garante que o state.rag_service é o mock
            test_client.app.state.rag_service = mock_rag_service
            yield test_client
