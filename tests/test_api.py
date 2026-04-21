# =============================================================================
# test_api.py — Testes de integração dos endpoints da API
#
# Testa o comportamento dos endpoints HTTP sem depender de APIs externas.
# O RAGService é mockado via conftest.py para resposta controlada.
# =============================================================================

import pytest


class TestHealthCheck:
    """Testes do endpoint /health"""

    def test_health_returns_200(self, client):
        """O health check deve retornar HTTP 200"""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_correct_body(self, client):
        """O health check deve retornar status 'healthy' e o nome do serviço"""
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "iasimples-api"
        assert "version" in data


class TestAskEndpoint:
    """Testes do endpoint POST /ask"""

    def test_ask_returns_200_with_valid_question(self, client):
        """Uma pergunta válida deve retornar HTTP 200 com campo 'answer'"""
        response = client.post("/ask", json={"question": "Qual o prazo de reembolso?"})
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert isinstance(data["answer"], str)
        assert len(data["answer"]) > 0

    def test_ask_calls_rag_service(self, client, mock_rag_service):
        """O endpoint deve delegar a pergunta ao RAGService"""
        question = "Posso cancelar meu contrato?"
        client.post("/ask", json={"question": question})
        # Verifica que o RAGService foi chamado com a pergunta correta
        mock_rag_service.answer.assert_called_with(question)

    def test_ask_empty_string_returns_422(self, client):
        """Pergunta vazia ('') deve falhar na validação Pydantic (HTTP 422)"""
        response = client.post("/ask", json={"question": ""})
        assert response.status_code == 422

    def test_ask_whitespace_only_returns_400(self, client):
        """Pergunta só com espaços deve retornar HTTP 400 após sanitização"""
        response = client.post("/ask", json={"question": "   "})
        assert response.status_code == 400

    def test_ask_missing_question_field_returns_422(self, client):
        """Body sem o campo 'question' deve retornar HTTP 422"""
        response = client.post("/ask", json={})
        assert response.status_code == 422

    def test_ask_question_too_long_returns_422(self, client):
        """Pergunta com mais de 500 caracteres deve retornar HTTP 422"""
        long_question = "a" * 501
        response = client.post("/ask", json={"question": long_question})
        assert response.status_code == 422

    def test_ask_strips_trailing_whitespace(self, client, mock_rag_service):
        """Espaços extras no início/fim devem ser removidos antes de processar"""
        question = "  Qual o prazo?  "
        client.post("/ask", json={"question": question})
        # O RAGService deve receber a pergunta sem os espaços extras
        mock_rag_service.answer.assert_called_with(question.strip())

    def test_ask_returns_rag_service_answer(self, client, mock_rag_service):
        """A resposta do endpoint deve ser exatamente o que o RAGService retornou"""
        expected_answer = "Resposta simulada para teste."
        mock_rag_service.answer.return_value = expected_answer

        response = client.post("/ask", json={"question": "Alguma pergunta?"})
        assert response.json()["answer"] == expected_answer

    def test_ask_handles_rag_service_exception(self, client, mock_rag_service):
        """Exceção no RAGService deve retornar HTTP 500"""
        mock_rag_service.answer.side_effect = Exception("Erro simulado")
        response = client.post("/ask", json={"question": "Pergunta que causa erro?"})
        assert response.status_code == 500
        # Verifica que o detalhe do erro não expõe informações técnicas
        assert "Erro simulado" not in response.text
        # Reseta o side_effect para não afetar outros testes
        mock_rag_service.answer.side_effect = None

    def test_ask_wrong_method_returns_405(self, client):
        """GET em /ask deve retornar HTTP 405 (Method Not Allowed)"""
        response = client.get("/ask")
        assert response.status_code == 405

    def test_ask_non_existent_endpoint_returns_404(self, client):
        """Endpoint inexistente deve retornar HTTP 404"""
        response = client.post("/perguntar", json={"question": "Teste"})
        assert response.status_code == 404
