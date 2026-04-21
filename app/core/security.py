# =============================================================================
# security.py — Configurações de segurança da API
# Centraliza o rate limiter para ser importado por main.py e pelas rotas.
# =============================================================================

from slowapi import Limiter
from slowapi.util import get_remote_address

# ─────────────────────────────────────────────────────────────────────────────
# Rate Limiter global
# key_func=get_remote_address: identifica clientes pelo IP de origem
# Isso garante que o limite é por cliente, não por toda a aplicação
# ─────────────────────────────────────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address)
