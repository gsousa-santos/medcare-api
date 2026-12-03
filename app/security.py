import json
import os
from secrets import compare_digest

from fastapi import Depends
from fastapi.security import APIKeyHeader

from app.services import ErroNegocio


cabecalho_api_key = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
)

#vai ler a chave e encontrar o cfp correspondente
def autenticar_paciente(
    chave: str | None = Depends(cabecalho_api_key),
) -> str:
    chaves_por_cpf = json.loads(os.getenv("MEDCARE_API_KEYS", "{}"))

    if chave:
        for cpf, chave_configurada in chaves_por_cpf.items():
            if compare_digest(
                chave.encode("utf-8"),
                chave_configurada.encode("utf-8"),
            ):
                return cpf

    raise ErroNegocio(
        401,
        "NAO_AUTORIZADO",
        "O cabeçalho X-API-Key está ausente ou é inválido.",
    )


def verificar_titular(cpf_autenticado: str, cpf_solicitado: str) -> None:
    if cpf_autenticado != cpf_solicitado:
        raise ErroNegocio(
            403,
            "ACESSO_NEGADO",
            "Você só pode acessar ou alterar seus próprios agendamentos.",
        )