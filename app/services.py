from datetime import datetime, timezone
from uuid import uuid4

from app.database import consultas, medicos
from app.schemas import (
    AgendarConsultaDTO,
    ConsultaDTO,
    MedicoDTO,
    CancelamentoDTO,
)


def listar_medicos(
    especialidade: str | None = None,
) -> list[MedicoDTO]: #função retorna uma lista de objetos, MedicoDTO
    resultado = []

    for medico in medicos:
        if especialidade is not None:
            filtro = especialidade.strip().upper()

            if medico["especialidade"] != filtro:
                continue

        medico_dto = MedicoDTO(
            id_medico=medico["id_medico"],
            nome=medico["nome"],
            especialidade=medico["especialidade"],
            crm=medico["crm"],
        )

        resultado.append(medico_dto)

    return resultado


class ErroNegocio(Exception):
    def __init__(
        self,
        status_code: int,
        codigo: str,
        mensagem: str,
    ):
        super().__init__(mensagem)

        self.status_code = status_code
        self.codigo = codigo
        self.mensagem = mensagem


def agendar_consulta(dados: AgendarConsultaDTO) -> ConsultaDTO:
    # 1. Exigir um fuso para comparar horários sem ambiguidade.
    if dados.data_hora.tzinfo is None:
        raise ErroNegocio( #raise interrompe a execução e informa o erro, para que não fique seguindo as etapas adiante
            400,
            "FUSO_HORARIO_OBRIGATORIO",
            "Informe o fuso horário na data, como -03:00 ou Z.",
        )

    horario = dados.data_hora.astimezone(timezone.utc)

    # 2. Impedir consultas no passado ou no momento atual.
    if horario <= datetime.now(timezone.utc):
        raise ErroNegocio(
            400,
            "DATA_HORA_INVALIDA",
            "A consulta deve ser agendada para uma data futura.",
        )

    # 3. Procurar o médico.
    medico_encontrado = None

    for medico in medicos:
        if medico["id_medico"] == dados.medico_id:
            medico_encontrado = medico
            break #se encontrou o médico para o laço/a busca

    if medico_encontrado is None:
        raise ErroNegocio(
            404,
            "MEDICO_NAO_ENCONTRADO",
            "O médico informado não existe.",
        )

    # 4. Verificar se o horário está ocupado.
    for consulta in consultas.values():
        mesmo_medico = consulta["medico_id"] == dados.medico_id
        mesmo_horario = consulta["data_hora"] == horario
        ocupa_horario = consulta["status"] != "CANCELADA"

        if mesmo_medico and mesmo_horario and ocupa_horario:
            raise ErroNegocio(
                409,
                "HORARIO_INDISPONIVEL",
                "O médico já possui uma consulta nesse horário.",
            )

    # 5. Preparar o registro interno.
    id_consulta = f"CNS-{uuid4().hex}" #uuid4().hex gera um identificador aletório

    nova_consulta = {
        "id_consulta": id_consulta,
        "paciente_cpf": dados.paciente_cpf,
        "paciente_nome": dados.paciente_nome,
        "medico_id": dados.medico_id,
        "data_hora": horario,
        "sintomas_relatados": dados.sintomas_relatados,
        "link_sala_virtual": (
            f"https://medcare.example/salas/{id_consulta}"
        ),
        "status": "AGENDADA",
    }

    # 6. Construir e validar a resposta pública.
    resposta = ConsultaDTO(
        id_consulta=nova_consulta["id_consulta"],
        paciente_nome=nova_consulta["paciente_nome"],
        medico_nome=medico_encontrado["nome"],
        especialidade=medico_encontrado["especialidade"],
        data_hora=nova_consulta["data_hora"],
        link_sala_virtual=nova_consulta["link_sala_virtual"],
        status=nova_consulta["status"],
    )

    # 7. Salvar e retornar.
    consultas[id_consulta] = nova_consulta

    return resposta


def consultar_agendamentos(cpf: str) -> list[ConsultaDTO]:
    resultado = []

    for consulta in consultas.values():
        if consulta["paciente_cpf"] != cpf:
            continue

        medico_encontrado = None

        for medico in medicos:
            if medico["id_medico"] == consulta["medico_id"]:
                medico_encontrado = medico
                break

        if medico_encontrado is None:
            raise ErroNegocio(
                404,
                "MEDICO_NAO_ENCONTRADO",
                "O médico vinculado à consulta não foi encontrado.",
            )

        consulta_dto = ConsultaDTO(
            id_consulta=consulta["id_consulta"],
            paciente_nome=consulta["paciente_nome"],
            medico_nome=medico_encontrado["nome"],
            especialidade=medico_encontrado["especialidade"],
            data_hora=consulta["data_hora"],
            link_sala_virtual=consulta["link_sala_virtual"],
            status=consulta["status"],
        )

        resultado.append(consulta_dto)

    if not resultado:
        raise ErroNegocio(
            404,
            "AGENDAMENTOS_NAO_ENCONTRADOS",
            "O paciente não possui agendamentos.",
        )

    return resultado


def cancelar_consulta(
    id_consulta: str,
    cpf_autenticado: str,
) -> CancelamentoDTO:
    consulta = consultas.get(id_consulta)

    if consulta is None:
        raise ErroNegocio(
            404,
            "CONSULTA_NAO_ENCONTRADA",
            "A consulta informada não existe.",
        )

    if consulta["paciente_cpf"] != cpf_autenticado:
        raise ErroNegocio(
            403,
            "ACESSO_NEGADO",
            "Você só pode cancelar agendamentos do seu cpf.",
        )

    if consulta["status"] == "REALIZADA":
        raise ErroNegocio(
            400,
            "CONSULTA_JA_REALIZADA",
            "A consulta já foi realizada, não pode ser cancelada.",
        )

    consulta["status"] = "CANCELADA"

    return CancelamentoDTO(
        mensagem="Consulta cancelada com sucesso.",
        id_consulta=id_consulta,
    )