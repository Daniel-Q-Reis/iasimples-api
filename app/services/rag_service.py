# =============================================================================
# rag_service.py — Orquestrador do pipeline RAG completo
#
# RAG = Retrieval-Augmented Generation (Geração Aumentada por Recuperação)
#
# O que é RAG?
# Em vez de enviar a pergunta diretamente para a IA (o que geraria respostas
# genéricas ou inventadas), o RAG primeiro RECUPERA os trechos mais relevantes
# dos documentos e os injeta no prompt como CONTEXTO. A IA então gera
# uma resposta fundamentada nesses documentos específicos.
#
# Pipeline:
#   Pergunta → [VectorStore.search()] → Contexto relevante
#           → [Prompt Assembly]       → Prompt com contexto
#           → [Azure OpenAI]          → Resposta fundamentada
#
# Benefícios:
# - Respostas fundamentadas em documentos reais (não alucinações)
# - A IA sabe quando a informação não está disponível (out-of-context)
# - Referências rastreáveis (sabemos de qual documento veio a resposta)
# =============================================================================

import logging
from typing import List, Dict, Any

from openai import AzureOpenAI

from app.core.config import get_settings
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)
settings = get_settings()

# =============================================================================
# System Prompt — Instrução central do comportamento da IA
#
# Este prompt é crítico para o RAG funcionar corretamente:
# 1. Define que a IA só deve usar o contexto fornecido
# 2. Instrui a IA a admitir quando não tem informação (anti-alucinação)
# 3. Define o idioma de resposta
# 4. Lida com perguntas ambíguas de forma inteligente
#
# O {context} é substituído dinamicamente com os chunks recuperados.
# =============================================================================
SYSTEM_PROMPT_TEMPLATE = """Você é um assistente corporativo prestativo e preciso.

REGRAS IMPORTANTES:
1. Responda APENAS com base nas informações presentes no CONTEXTO abaixo.
2. Se o contexto não contiver informação suficiente para responder, diga claramente: \
"Essa informação não está disponível nos documentos consultados."
3. NÃO use conhecimento externo ou inventar respostas.
4. Responda sempre em Português (Brasil).
5. Se a pergunta for ambígua, tente interpretá-la dentro do contexto disponível \
e forneça a resposta mais útil possível. Se necessário, mencione a interpretação adotada.
6. Seja direto, objetivo e claro.

CONTEXTO DOS DOCUMENTOS:
{context}
"""


class RAGService:
    """
    Orquestra o pipeline RAG: recuperação de contexto + geração de resposta.

    Combina o VectorStore (para busca semântica) com o Azure OpenAI
    (para geração de linguagem natural fundamentada no contexto).
    """

    def __init__(self, vector_store: VectorStore):
        """
        Inicializa o serviço RAG com o VectorStore já indexado e
        cria o cliente Azure OpenAI usando as configurações do .env.

        Args:
            vector_store: Instância de VectorStore com índice já construído
        """
        self.vector_store = vector_store

        # Inicializa o cliente Azure OpenAI com credenciais do .env
        # A key é passada via config — nunca hardcoded aqui
        self.client = AzureOpenAI(
            api_version=settings.AZURE_OPENAI_API_VERSION,
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
        )

        logger.info(
            "RAGService inicializado | Deployment: %s | API Version: %s",
            settings.AZURE_OPENAI_DEPLOYMENT,
            settings.AZURE_OPENAI_API_VERSION,
        )

    def _build_context(self, chunks: List[Dict[str, Any]]) -> str:
        """
        Monta o bloco de contexto a partir dos chunks recuperados.

        Cada chunk é apresentado com sua fonte e score de similaridade,
        facilitando o rastreamento da origem da informação.

        Args:
            chunks: Lista de chunks retornados pelo VectorStore

        Returns:
            String formatada com o contexto para injetar no prompt
        """
        context_parts = []

        for i, chunk in enumerate(chunks, start=1):
            # Formata cada trecho com identificação da fonte
            # Score: valor de similaridade de cosseno (0 a 1 — quanto maior, mais relevante)
            part = (
                f"[Trecho {i} | Fonte: {chunk['source']} "
                f"| Relevância: {chunk['score']:.2f}]\n"
                f"{chunk['content']}"
            )
            context_parts.append(part)

        # Separa os trechos com linha divisória para clareza
        return "\n\n---\n\n".join(context_parts)

    def answer(self, question: str) -> str:
        """
        Responde uma pergunta usando o pipeline RAG completo.

        Etapas:
        1. Busca semântica: recupera os chunks mais relevantes do VectorStore
        2. Montagem do contexto: formata os chunks como contexto estruturado
        3. Construção do prompt: injeta contexto no system prompt
        4. Geração: envia para o Azure OpenAI e retorna a resposta

        Args:
            question: Pergunta do usuário em texto livre

        Returns:
            Resposta gerada pela IA fundamentada nos documentos
        """
        logger.info("Processando pergunta: '%s'", question[:80])

        # ── Etapa 1: Recuperação BM25 ────────────────────────────────────────
        relevant_chunks = self.vector_store.search(
            query=question,
            top_k=settings.TOP_K_CHUNKS,
        )

        # ── Etapa 2: Montagem do contexto ───────────────────────────────────
        if relevant_chunks:
            context = self._build_context(relevant_chunks)
        else:
            # Sem chunks relevantes: informa ao LLM que não há contexto disponível.
            # Isso permite que o modelo responda de forma natural ("não encontrado")
            # em vez de retornar uma string hardcoded não-natural.
            logger.warning("Nenhum chunk relevante encontrado — usando contexto vazio")
            context = "[Nenhum trecho relevante encontrado nos documentos para esta pergunta.]"

        # ── Etapa 3: Construção do prompt com contexto injetado ─────────────
        system_message = SYSTEM_PROMPT_TEMPLATE.format(context=context)

        # ── Etapa 4: Geração via Azure OpenAI ───────────────────────────────
        logger.info(
            "Enviando para Azure OpenAI | Chunks: %d | Contexto: %d chars",
            len(relevant_chunks),
            len(context),
        )

        response = self.client.chat.completions.create(
            model=settings.AZURE_OPENAI_DEPLOYMENT,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": question},
            ],
            max_completion_tokens=settings.MAX_COMPLETION_TOKENS,
        )

        answer_text = response.choices[0].message.content
        logger.info("Resposta gerada com sucesso (%d chars)", len(answer_text))

        return answer_text
