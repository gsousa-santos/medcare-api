from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class MedicoDTO(BaseModel): #defição de como um médico deve aparecer na resposta
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
    )

    id_medico: str
    nome: str
    especialidade: str
    crm: str


class AgendarConsultaDTO(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    paciente_cpf: str = Field( #Field define as retrições de cada campo
        strict=True,
        pattern=r"^[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}$", #define o formato do CPF.
    )

    paciente_nome: str = Field(
        strict=True,
        min_length=1,
    )

    medico_id: str = Field(
        strict=True,
        min_length=1,
    )

    data_hora: datetime #data com hora

    sintomas_relatados: str | None = Field(
        default=None, #permite a ausencia de valor, inserir os sintomas não é obrigatório
        strict=True,
    )

class ConsultaDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_consulta: str
    paciente_nome: str
    medico_nome: str
    especialidade: str
    data_hora: datetime
    link_sala_virtual: HttpUrl #valida se o valor tem formato de URL HTTP ou HTTPS
    status: Literal["AGENDADA", "REALIZADA", "CANCELADA"] #limita o status aos três valores inseridos


class ErroPadronizadoDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo_erro: str
    mensagem: str
    timestamp: datetime


class CancelamentoDTO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mensagem: str
    id_consulta: str