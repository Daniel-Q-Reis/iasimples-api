# =============================================================================
# test_rag.py — Testes unitários do pipeline RAG
#
# Testa os componentes individuais do pipeline RAG de forma isolada.
# O objetivo é garantir que cada peça funciona corretamente antes de
# integrar tudo no endpoint.
# =============================================================================

import os
import pytest
from unittest.mock import MagicMock, patch

# Garante variáveis de ambiente antes dos imports da app
os.environ.setdefault("AZURE_OPENAI_ENDPOINT", "https://test.example.com/")
os.environ.setdefault("AZURE_OPENAI_API_KEY", "test-key-nao-real")
os.environ.setdefault("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
os.environ.setdefault("AZURE_OPENAI_DEPLOYMENT", "gpt-5.4-mini")
os.environ.setdefault("DOCUMENTS_DIR", "documents")

from app.services.document_loader import chunk_text, load_and_chunk_all_documents


# =============================================================================
# Testes de chunk_text — Função pura, sem dependências externas
# =============================================================================

class TestChunkText:
    """Testes unitários da função de chunking de texto."""

    def test_chunk_simple_text(self):
        """Texto maior que chunk_size deve gerar múltiplos chunks"""
        # Cria um texto com 600 palavras
        text = " ".join(["palavra"] * 600)
        chunks = chunk_text(text, "test.txt", chunk_size=500, chunk_overlap=50)
        assert len(chunks) > 1, "Texto maior que chunk_size deve gerar múltiplos chunks"

    def test_chunk_preserves_source(self):
        """Todos os chunks devem ter o campo 'source' com o nome do arquivo"""
        text = " ".join(["palavra"] * 100)
        chunks = chunk_text(text, "meu_documento.txt", chunk_size=50, chunk_overlap=10)
        for chunk in chunks:
            assert chunk["source"] == "meu_documento.txt"

    def test_chunk_has_required_fields(self):
        """Cada chunk deve ter os campos 'content', 'source' e 'chunk_index'"""
        text = " ".join(["palavra"] * 100)
        chunks = chunk_text(text, "doc.txt", chunk_size=50, chunk_overlap=10)
        for chunk in chunks:
            assert "content" in chunk
            assert "source" in chunk
            assert "chunk_index" in chunk

    def test_chunk_indices_are_sequential(self):
        """Os chunk_index devem ser sequenciais começando em 0"""
        text = " ".join(["palavra"] * 300)
        chunks = chunk_text(text, "doc.txt", chunk_size=100, chunk_overlap=10)
        for i, chunk in enumerate(chunks):
            assert chunk["chunk_index"] == i

    def test_chunk_empty_text_returns_empty_list(self):
        """Texto vazio deve retornar lista vazia"""
        chunks = chunk_text("", "doc.txt")
        assert chunks == []

    def test_chunk_whitespace_only_returns_empty(self):
        """Texto com apenas espaços deve retornar lista vazia"""
        chunks = chunk_text("   \n\t  ", "doc.txt")
        assert chunks == []

    def test_chunk_short_text_fits_in_one_chunk(self):
        """Texto menor que chunk_size deve caber em um único chunk"""
        text = "Texto curto com poucas palavras"
        chunks = chunk_text(text, "doc.txt", chunk_size=500, chunk_overlap=50)
        assert len(chunks) == 1
        assert chunks[0]["content"] == text

    def test_chunk_cleans_extra_whitespace(self):
        """Múltiplos espaços/newlines devem ser normalizados para um espaço"""
        text = "palavra1   \n\n   palavra2\t\tpalavra3"
        chunks = chunk_text(text, "doc.txt", chunk_size=500, chunk_overlap=50)
        # Verifica que não há espaços duplos no conteúdo
        assert "  " not in chunks[0]["content"]


# =============================================================================
# Testes do VectorStore — Usa modelos reais (marcados como integration)
# Esses testes rodam dentro do Docker onde o modelo está pré-baixado
# =============================================================================

class TestVectorStore:
    """
    Testes unitários do VectorStore com BM25.
    Não requerem download de modelos — execução instantânea.
    """

    def test_build_index_and_search(self):
        """Deve indexar chunks e retornar o mais relevante para a query"""
        from app.services.vector_store import VectorStore

        store = VectorStore()
        chunks = [
            {"content": "O prazo de reembolso é de 30 dias corridos.", "source": "doc.txt", "chunk_index": 0},
            {"content": "O contrato pode ser cancelado com aviso prévio.", "source": "doc.txt", "chunk_index": 1},
            {"content": "O suporte funciona de segunda a sexta.", "source": "doc.txt", "chunk_index": 2},
        ]
        store.build_index(chunks)

        # Busca por termos diretamente relacionados ao primeiro chunk
        results = store.search("prazo reembolso dias")
        assert len(results) > 0
        assert "content" in results[0]
        # Score BM25 deve ser positivo (há tokens em comum)
        assert "score" in results[0]
        assert results[0]["score"] > 0

    def test_search_returns_most_relevant_first(self):
        """O resultado com maior score BM25 deve aparecer primeiro"""
        from app.services.vector_store import VectorStore

        store = VectorStore()
        chunks = [
            {"content": "O prazo de reembolso é de 30 dias úteis após aprovação.", "source": "reembolso.txt", "chunk_index": 0},
            {"content": "O time de futebol treina toda semana no campo.", "source": "outro.txt", "chunk_index": 0},
            # Terceiro chunk neutro: garante que o IDF não zere os termos exclusivos
            {"content": "O contrato tem vigência de 12 meses renováveis.", "source": "contrato.txt", "chunk_index": 0},
        ]
        store.build_index(chunks)

        results = store.search("prazo reembolso")
        # O chunk sobre reembolso deve vir primeiro (maior score BM25)
        assert len(results) > 0
        assert results[0]["source"] == "reembolso.txt"

    def test_search_returns_empty_for_no_match(self):
        """Query sem nenhum token em comum com o corpus retorna lista vazia"""
        from app.services.vector_store import VectorStore

        store = VectorStore()
        chunks = [
            {"content": "O prazo de reembolso é de 30 dias.", "source": "doc.txt", "chunk_index": 0},
        ]
        store.build_index(chunks)

        # Query completamente diferente do corpus — BM25 score = 0
        results = store.search("xyzabc qwerty")
        assert results == []

    def test_search_on_empty_index_returns_empty(self):
        """Buscar em índice vazio deve retornar lista vazia sem erro"""
        from app.services.vector_store import VectorStore

        store = VectorStore()
        results = store.search("qualquer pergunta")
        assert results == []

    def test_build_index_with_empty_chunks(self):
        """Construir índice com lista vazia não deve lançar exceção"""
        from app.services.vector_store import VectorStore

        store = VectorStore()
        store.build_index([])  # Não deve levantar exceção
        results = store.search("pergunta qualquer")
        assert results == []


# =============================================================================
# Testes do RAGService — Mock do Azure OpenAI para não fazer chamadas reais
# =============================================================================

class TestRAGService:
    """Testes unitários do RAGService com Azure OpenAI mockado."""

    def test_answer_uses_vector_store(self):
        """O RAGService deve chamar o VectorStore para buscar contexto"""
        from app.services.rag_service import RAGService

        # Mock do VectorStore
        mock_store = MagicMock()
        mock_store.search.return_value = [
            {"content": "Conteúdo relevante.", "source": "doc.txt", "score": 0.9}
        ]

        # Mock do cliente Azure OpenAI
        with patch("app.services.rag_service.AzureOpenAI") as MockClient:
            # Simula a resposta da API Azure OpenAI
            mock_response = MagicMock()
            mock_response.choices[0].message.content = "Resposta gerada pela IA."
            MockClient.return_value.chat.completions.create.return_value = mock_response

            service = RAGService(vector_store=mock_store)
            answer = service.answer("Qual o prazo de reembolso?")

            # Verifica que o VectorStore foi consultado
            mock_store.search.assert_called_once()
            # Verifica que a resposta foi retornada
            assert answer == "Resposta gerada pela IA."

    def test_answer_returns_fallback_when_no_chunks(self):
        """Sem chunks relevantes, deve retornar mensagem de fallback"""
        from app.services.rag_service import RAGService

        mock_store = MagicMock()
        mock_store.search.return_value = []  # Sem chunks relevantes

        with patch("app.services.rag_service.AzureOpenAI"):
            service = RAGService(vector_store=mock_store)
            answer = service.answer("Pergunta sem contexto relevante")

            # Deve retornar mensagem informativa, não uma exceção
            assert isinstance(answer, str)
            assert len(answer) > 0
