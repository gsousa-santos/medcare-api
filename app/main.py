from fastapi import FastAPI #importação da classe para criar a aplicação
from fastapi.openapi.utils import get_openapi
from fastapi import Depends

from fastapi.middleware.cors import CORSMiddleware

from app.security import autenticar_paciente, verificar_titular

from datetime import datetime, timezone

from fastapi import Request, Path
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas import (
    AgendarConsultaDTO,
    ConsultaDTO,
    ErroPadronizadoDTO,
    MedicoDTO,
    CancelamentoDTO,
)

from app.services import (
    ErroNegocio,
    agendar_consulta,
    consultar_agendamentos,
    listar_medicos,
    cancelar_consulta,
)

app = FastAPI(title="MedCare API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)

@app.get("/api/v1/health", tags=["Sistema"])
def healthcheck() -> dict[str, str]:
    return {"status": "ONLINE", "servico": "MedCare API"}

@app.exception_handler(ErroNegocio)
async def tratar_erro_negocio(
    request: Request,
    erro: ErroNegocio,
) -> JSONResponse:
    resposta = ErroPadronizadoDTO(
        codigo_erro=erro.codigo,
        mensagem=erro.mensagem,
        timestamp=datetime.now(timezone.utc),
    )

    return JSONResponse(
        status_code=erro.status_code,
        content=resposta.model_dump(mode="json"), #converte o DTO para dados JSON
    )

@app.exception_handler(RequestValidationError)
async def tratar_erro_validacao(
    request: Request,
    erro: RequestValidationError,
) -> JSONResponse:
    resposta = ErroPadronizadoDTO(
        codigo_erro="DADOS_INVALIDOS",
        mensagem=(
            "Verifique os campos obrigatórios, "
            "os tipos e os formatos dos dados enviados."
        ),
        timestamp=datetime.now(timezone.utc),
    )

    return JSONResponse(
        status_code=400,
        content=resposta.model_dump(mode="json"),
    )

@app.get( #Registra uma rota. Quando chegar uma requisição HTTP do tipo GET para o caminho, a função abaixo será executada.
    "/api/v1/medicos",
    response_model=list[MedicoDTO],
    tags=["Médicos"],
)
def obter_medicos(
    especialidade: str | None = None,
) -> list[MedicoDTO]:
    """Lista médicos, com filtro opcional por especialidade."""
    return listar_medicos(especialidade)

@app.post(
    "/api/v1/consultas",
    response_model=ConsultaDTO,
    status_code=201,
    tags=["Consultas"],
    responses={
        400: {
            "model": ErroPadronizadoDTO,
            "description": "Dados inválidos. Confira novamente",
        },
        404: {
            "model": ErroPadronizadoDTO,
            "description": "Médico não encontrado.",
        },
        409: {
            "model": ErroPadronizadoDTO,
            "description": "Desculpe, horário indisponível.",
        },
    },
)
def criar_consulta(
    dados: AgendarConsultaDTO,
    cpf_autenticador: str = Depends(autenticar_paciente), #vverificar a chave antes de criar a consulta
) -> ConsultaDTO:
    """Agenda uma consulta virtual com um médico."""
    verificar_titular(cpf_autenticador, dados.paciente_cpf)
    return agendar_consulta(dados)

@app.get(
    "/api/v1/consultas/paciente/{cpf}",
    response_model=list[ConsultaDTO],
    tags=["Consultas"],
    responses={
        400: {
            "model": ErroPadronizadoDTO,
            "description": "CPF em formato inválido.",
        },
        404: {
            "model": ErroPadronizadoDTO,
            "description": "Paciente sem agendamentos.",
        },
        401: {
            "model": ErroPadronizadoDTO,
            "description": "Chave ausente ou inválida.", 
        },
        403:{
            "model": ErroPadronizadoDTO,
            "description": "O CPF informado pertence a outro paciente.",
        },
    },
)
def obter_agendamentos(
    cpf: str = Path(
        ...,
        pattern=r"^[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}$",
        description="CPF no formato XXX.XXX.XXX-XX.",
    ),
    cpf_autenticado: str = Depends(autenticar_paciente),
) -> list[ConsultaDTO]:
    """Consulta os agendamentos e o histórico do paciente."""
    verificar_titular(cpf_autenticado, cpf) #para nao trocar o cpf na url e acessar dados de outro
    return consultar_agendamentos(cpf)

@app.delete(
    "/api/v1/consultas/{id_consulta}",
    response_model=CancelamentoDTO,
    status_code=200,
    tags=["Consultas"],
    responses={
        400: {
            "model": ErroPadronizadoDTO,
            "description": "A consulta já foi realizada.",
        },
        401: {
            "model": ErroPadronizadoDTO,
            "description": "Chave ausente ou inválida.",
        },
        403: {
            "model": ErroPadronizadoDTO,
            "description": "O paciente não pode cancelar esta consulta.",
        },
        404: {
            "model": ErroPadronizadoDTO,
            "description": "Consulta não encontrada.",
        },
    },
)
def excluir_agendamento(
    id_consulta: str,
    cpf_autenticado: str = Depends(autenticar_paciente),
) -> CancelamentoDTO:
    """Cancela uma consulta, preservando seu histórico."""
    return cancelar_consulta(id_consulta, cpf_autenticado)


def gerar_openapi_personalizado():
    if app.openapi_schema is not None:
        return app.openapi_schema

    esquema = get_openapi( #gerar a documentação com base nas rotas
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    for caminho in esquema["paths"].values():
        for operacao in caminho.values():
            respostas = operacao.get("responses", {})
            respostas.pop("422", None) #remove respostas 422

    app.openapi_schema = esquema #guarda os resultados

    return esquema


app.openapi = gerar_openapi_personalizado