# =============================================================================
# config.py — Configurações centralizadas da aplicação
# Usa pydantic-settings para carregar variáveis de ambiente do .env
# automaticamente, com type-safety e valores padrão seguros.
# =============================================================================

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Classe de configuração da aplicação.

    Todas as variáveis são carregadas do arquivo .env automaticamente.
    O uso de pydantic-settings garante:
    - Validação de tipos em tempo de inicialização
    - Falha rápida se variáveis obrigatórias estiverem ausentes
    - Nunca hardcoded — tudo vem do ambiente
    """

    # -------------------------------------------------------------------------
    # Azure OpenAI — Configurações de conexão com o modelo de IA
    # Obrigatórias: sem valores padrão para forçar configuração explícita
    # -------------------------------------------------------------------------

    # URL base do recurso Azure OpenAI (ex: https://meu-recurso.cognitiveservices.azure.com/)
    AZURE_OPENAI_ENDPOINT: str

    # Chave de autenticação da API — nunca exponha em logs ou respostas
    AZURE_OPENAI_API_KEY: str

    # Versão da API a usar (define quais features estão disponíveis)
    AZURE_OPENAI_API_VERSION: str = "2024-12-01-preview"

    # Nome do deployment configurado no Azure OpenAI Studio
    AZURE_OPENAI_DEPLOYMENT: str = "gpt-5.4-mini"

    # -------------------------------------------------------------------------
    # Pipeline RAG — Controla como os documentos são processados e buscados
    # -------------------------------------------------------------------------

    # Tamanho de cada chunk em palavras (500 = boa granularidade para RAG)
    CHUNK_SIZE: int = 500

    # Sobreposição entre chunks em palavras (preserva contexto nas bordas)
    CHUNK_OVERLAP: int = 50

    # Quantidade de chunks retornados na busca semântica (top-K)
    TOP_K_CHUNKS: int = 3

    # Máximo de tokens na resposta gerada pela IA
    MAX_COMPLETION_TOKENS: int = 2048

    # Tamanho máximo da pergunta em caracteres (proteção contra inputs abusivos)
    MAX_QUESTION_LENGTH: int = 500

    # -------------------------------------------------------------------------
    # Configurações da API
    # -------------------------------------------------------------------------

    # Limite de requisições por IP — formato: "N/periodo" (ex: 10/minute)
    RATE_LIMIT: str = "10/minute"

    # Origens CORS permitidas (use * em dev, restrinja em produção)
    CORS_ORIGINS: str = "*"

    # Diretório com os documentos fonte (.txt e .pdf)
    DOCUMENTS_DIR: str = "documents"

    # Configuração do pydantic-settings:
    # - Lê do arquivo .env
    # - Ignora campos extras que não estejam mapeados na classe
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """
    Retorna a instância de configurações (singleton via cache).
    O @lru_cache garante que o .env é lido apenas uma vez por processo,
    melhorando performance e evitando leituras repetidas em disco.
    """
    return Settings()
