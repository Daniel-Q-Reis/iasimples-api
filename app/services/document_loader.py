# =============================================================================
# document_loader.py — Carregamento e chunking de documentos
#
# Responsabilidade: ler arquivos .txt e .pdf do diretório de documentos,
# extrair o texto puro e dividi-lo em chunks menores para indexação.
#
# Por que chunking?
# Modelos de embedding têm limite de tokens. Dividir o texto em pedaços
# menores permite indexar documentos grandes e recuperar só o trecho
# relevante para cada pergunta, em vez de passar o documento inteiro para a IA.
# =============================================================================

import re
import logging
from pathlib import Path
from typing import List, Dict, Any

import pdfplumber

from app.core.config import get_settings

# Logger para rastrear o processo de carregamento sem expor dados sensíveis
logger = logging.getLogger(__name__)

# Carrega as configurações uma vez (singleton cacheado)
settings = get_settings()


def load_txt(path: Path) -> str:
    """
    Lê um arquivo de texto puro (.txt) em codificação UTF-8.

    Args:
        path: Caminho absoluto para o arquivo .txt

    Returns:
        Conteúdo completo do arquivo como string
    """
    logger.info("Carregando arquivo TXT: %s", path.name)
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def load_pdf(path: Path) -> str:
    """
    Extrai texto de um arquivo PDF usando pdfplumber.
    pdfplumber é mais preciso que PyPDF2 para textos com tabelas e colunas.

    Args:
        path: Caminho absoluto para o arquivo .pdf

    Returns:
        Texto extraído de todas as páginas, separadas por newline
    """
    logger.info("Carregando arquivo PDF: %s", path.name)
    text_parts = []

    with pdfplumber.open(path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
            else:
                logger.warning("Página %d de %s não tem texto extraível", page_num, path.name)

    return "\n".join(text_parts)


def load_documents(documents_dir: str = None) -> List[Dict[str, Any]]:
    """
    Carrega todos os documentos .txt e .pdf do diretório configurado.

    Args:
        documents_dir: Caminho para o diretório. Se None, usa o da configuração.

    Returns:
        Lista de dicts com 'source' (nome do arquivo) e 'content' (texto extraído)
    """
    dir_path = Path(documents_dir or settings.DOCUMENTS_DIR)

    # Verifica se o diretório existe antes de tentar listar
    if not dir_path.exists():
        logger.error("Diretório de documentos não encontrado: %s", dir_path)
        return []

    documents = []
    supported_extensions = {".txt", ".pdf"}

    for file_path in sorted(dir_path.iterdir()):
        # Ignora arquivos com extensões não suportadas
        if file_path.suffix.lower() not in supported_extensions:
            logger.debug("Ignorando arquivo não suportado: %s", file_path.name)
            continue

        try:
            if file_path.suffix.lower() == ".txt":
                text = load_txt(file_path)
            else:
                text = load_pdf(file_path)

            # Só adiciona documentos com conteúdo real
            if text.strip():
                documents.append({
                    "source": file_path.name,
                    "content": text,
                })
                logger.info("Documento carregado: %s (%d chars)", file_path.name, len(text))
            else:
                logger.warning("Documento vazio ignorado: %s", file_path.name)

        except Exception as exc:
            # Loga o erro mas continua processando os outros documentos
            logger.error("Erro ao carregar %s: %s", file_path.name, str(exc))

    logger.info("Total de documentos carregados: %d", len(documents))
    return documents


def chunk_text(
    text: str,
    source: str,
    chunk_size: int = None,
    chunk_overlap: int = None,
) -> List[Dict[str, Any]]:
    """
    Divide um texto em chunks sobrepostos (sliding window).

    Estratégia de chunking por palavras:
    - Divide o texto em palavras
    - Cada chunk tem `chunk_size` palavras
    - Chunks consecutivos se sobrepõem em `chunk_overlap` palavras
    - A sobreposição preserva contexto nas bordas dos chunks

    Exemplo com chunk_size=5 e overlap=2:
        Texto: [A B C D E F G H]
        Chunk 1: [A B C D E]
        Chunk 2: [D E F G H]

    Args:
        text: Texto a ser dividido
        source: Nome do arquivo de origem (para rastreabilidade)
        chunk_size: Tamanho do chunk em palavras
        chunk_overlap: Sobreposição entre chunks em palavras

    Returns:
        Lista de dicts com 'content', 'source' e 'chunk_index'
    """
    size = chunk_size or settings.CHUNK_SIZE
    overlap = chunk_overlap or settings.CHUNK_OVERLAP

    # Remove espaços e newlines excessivos para texto mais limpo
    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        return []

    words = text.split()
    chunks = []
    i = 0

    while i < len(words):
        # Extrai as palavras deste chunk
        chunk_words = words[i: i + size]
        chunk_content = " ".join(chunk_words)

        chunks.append({
            "content": chunk_content,
            "source": source,
            "chunk_index": len(chunks),  # Índice sequencial dentro do documento
        })

        # Avança pela janela, subtraindo o overlap para a sobreposição
        i += size - overlap

        # Evita loop infinito se overlap >= size
        if size - overlap <= 0:
            break

    return chunks


def load_and_chunk_all_documents(documents_dir: str = None) -> List[Dict[str, Any]]:
    """
    Pipeline completo: carrega todos os documentos e divide em chunks.
    É o ponto de entrada chamado pelo startup da API.

    Args:
        documents_dir: Diretório dos documentos (opcional, usa config padrão)

    Returns:
        Lista de todos os chunks de todos os documentos, prontos para indexar
    """
    documents = load_documents(documents_dir)

    if not documents:
        logger.warning("Nenhum documento encontrado! A API responderá com informações limitadas.")
        return []

    all_chunks = []
    for doc in documents:
        chunks = chunk_text(doc["content"], doc["source"])
        all_chunks.extend(chunks)
        logger.info(
            "Documento '%s' gerou %d chunks",
            doc["source"],
            len(chunks),
        )

    logger.info("Total de chunks gerados: %d", len(all_chunks))
    return all_chunks
