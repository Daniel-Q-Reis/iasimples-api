# =============================================================================
# schemas.py — Modelos Pydantic de entrada e saída da API
# Define e valida o contrato de dados do endpoint POST /ask
# =============================================================================

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """
    Modelo de entrada do endpoint POST /ask.

    O Pydantic valida automaticamente:
    - Se o campo 'question' está presente (obrigatório)
    - Se o tamanho está entre o mínimo (1) e máximo (500) configurados
    - Retorna HTTP 422 com descrição clara se a validação falhar
    """

    question: str = Field(
        ...,                            # '...' = campo obrigatório (sem valor padrão)
        min_length=1,
        max_length=500,
        description="Pergunta a ser respondida com base nos documentos",
        examples=["Qual o prazo de reembolso?"],
    )


class AskResponse(BaseModel):
    """
    Modelo de saída do endpoint POST /ask.

    Garante que a resposta sempre terá o campo 'answer',
    tornando o contrato da API explícito e documentado automaticamente
    no Swagger UI (disponível em /docs).
    """

    answer: str = Field(
        ...,
        description="Resposta gerada pela IA com base nos documentos indexados",
    )
