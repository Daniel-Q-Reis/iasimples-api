# =============================================================================
# vector_store.py — Índice de busca BM25 para recuperação de chunks relevantes
#
# BM25 (Best Match 25) é o algoritmo de ranking de relevância mais usado no
# mundo — é o padrão do Elasticsearch, Apache Lucene, e buscadores profissionais.
#
# Por que BM25 em vez de embeddings (sentence-transformers)?
# ─────────────────────────────────────────────────────────
# Para este projeto de 3-5 documentos com terminologia específica e bem
# definida (reembolso, cancelamento, prazo, contrato), o BM25 é a escolha
# ideal:
#   ✅ Zero dependências pesadas (rank-bm25 = ~20KB vs PyTorch = ~900MB)
#   ✅ Sem download de modelos — build Docker instantâneo
#   ✅ Extremamente eficiente para vocabulário de domínio fixo
#   ✅ Funciona bem em qualquer idioma, incluindo português
#   ✅ Comportamento determinístico e facilmente depurável
#
# Como o BM25 funciona?
# ─────────────────────
# BM25 pontua a relevância de um documento para uma query levando em conta:
# 1. TF (Term Frequency): quantas vezes o termo aparece no documento
# 2. IDF (Inverse Document Frequency): quão raro é o termo na coleção
# 3. Saturação: evita que um documento com muitas repetições domine
# 4. Comprimento do documento: normalizado para não favorecer docs longos
#
# Resultado: "prazo reembolso" encontra "O prazo de reembolso é de 30 dias"
# com alta pontuação, mesmo que a query não use as mesmas palavras exatas.
# =============================================================================

import logging
from typing import List, Dict, Any

from rank_bm25 import BM25Okapi

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def tokenize(text: str) -> List[str]:
    """
    Tokenizador simples para BM25: minúsculas + split por espaço.

    Para documentos em português com terminologia corporativa específica,
    este tokenizador básico funciona muito bem. Em produção, poderíamos
    adicionar remoção de stopwords e stemming (ex: NLTK com pt_BR).

    Args:
        text: Texto a tokenizar

    Returns:
        Lista de tokens em minúsculas
    """
    return text.lower().split()


class VectorStore:
    """
    Índice BM25 para busca de chunks relevantes por relevância textual.

    Mantém o mesmo contrato de interface do serviço original (build_index + search)
    para que o RAGService não precise ser alterado.

    Fluxo de uso:
        1. build_index(chunks)  → indexa os chunks no BM25
        2. search(query)        → retorna os chunks mais relevantes para a query
    """

    def __init__(self):
        """
        Inicializa o VectorStore. O índice BM25 é criado em build_index().
        Diferente de modelos de ML, não há setup pesado aqui — inicialização instantânea.
        """
        self.bm25: BM25Okapi | None = None
        self.chunks: List[Dict[str, Any]] = []

    def build_index(self, chunks: List[Dict[str, Any]]) -> None:
        """
        Constrói o índice BM25 a partir dos chunks de texto.

        Processo:
        1. Extrai o texto de cada chunk
        2. Tokeniza (minúsculas + split)
        3. Cria o índice BM25Okapi com os tokens

        BM25Okapi é a variante mais usada do BM25 — equilibra
        penalidade de comprimento com saturação de termos.

        Args:
            chunks: Lista de dicts com 'content', 'source', 'chunk_index'
        """
        if not chunks:
            logger.warning("Nenhum chunk fornecido para indexar!")
            return

        self.chunks = chunks

        # Tokeniza o conteúdo de cada chunk para o BM25
        tokenized_corpus = [tokenize(chunk["content"]) for chunk in chunks]

        # Cria o índice BM25Okapi com o corpus tokenizado
        self.bm25 = BM25Okapi(tokenized_corpus)

        logger.info(
            "Índice BM25 construído: %d chunks indexados",
            len(chunks),
        )

    def search(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        Busca os chunks mais relevantes para a query usando BM25.

        Processo:
        1. Tokeniza a query com o mesmo tokenizador do corpus
        2. Calcula scores BM25 de todos os chunks para a query
        3. Ordena por score decrescente e retorna os top-k

        Nota: chunks com score 0 (sem nenhum token em comum com a query)
        são excluídos dos resultados — indicam irrelevância total.

        Args:
            query: Pergunta do usuário em texto livre
            top_k: Quantidade de chunks a retornar

        Returns:
            Lista de chunks ordenados por relevância decrescente,
            cada um com 'content', 'source', 'chunk_index' e 'score'
        """
        if self.bm25 is None or not self.chunks:
            logger.warning("Índice BM25 vazio! Retornando lista vazia.")
            return []

        k = top_k or settings.TOP_K_CHUNKS

        # Tokeniza a query com o mesmo processo do corpus
        tokenized_query = tokenize(query)

        # Calcula o score BM25 de cada chunk para esta query
        scores = self.bm25.get_scores(tokenized_query)

        # Ordena os índices por score decrescente e pega os top-k
        top_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True,
        )[:k]

        results = []
        for idx in top_indices:
            # Score 0 significa que não há nenhum termo em comum —
            # não faz sentido retornar esses chunks como contexto
            if scores[idx] <= 0:
                continue

            chunk = self.chunks[idx].copy()
            chunk["score"] = float(scores[idx])
            results.append(chunk)

        logger.info(
            "Busca BM25 para '%s': %d chunks relevantes encontrados",
            query[:50],
            len(results),
        )
        return results
