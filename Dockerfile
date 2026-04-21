# =============================================================================
# Dockerfile — iasimples-api
# Imagem base: Python 3.12 slim (Linux Debian)
# Roda em ambiente Linux isolado, independente do SO do desenvolvedor.
#
# Tamanho final da imagem: ~300MB (vs ~2GB com PyTorch/CUDA)
# O projeto usa BM25 para busca — sem modelos de ML para baixar.
# =============================================================================

FROM python:3.12-slim

# Variáveis de ambiente para otimizar o Python no container:
# PYTHONDONTWRITEBYTECODE: não gera arquivos .pyc desnecessários
# PYTHONUNBUFFERED: logs aparecem imediatamente (sem buffer)
# PIP_NO_CACHE_DIR: não cacheia downloads do pip (economiza espaço na imagem)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Instala dependências do SO:
# curl: usado no health check do docker-compose
# (build-essential não é mais necessário sem compilação de extensões C)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ─────────────────────────────────────────────────────────────────────────────
# Instala dependências Python em camada separada do código.
# Benefício: se apenas o código mudar, o Docker reutiliza esta camada
# do cache e não reinstala tudo — builds subsequentes ficam muito rápidos.
# ─────────────────────────────────────────────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do código (feito por último para aproveitar cache Docker)
COPY . .

EXPOSE 8000

# Comando padrão: sobe a API aceitando conexões de qualquer IP do container
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

