from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.database import consultas
from app.main import app


@pytest.fixture
def cliente():
    consultas.clear()

    with TestClient(app) as cliente_teste:
        yield cliente_teste

    consultas.clear()


@pytest.fixture
def dados_consulta():
    data_futura = datetime.now(timezone.utc) + timedelta(days=7)

    return {
        "paciente_cpf": "123.456.789-00",
        "paciente_nome": "Maria",
        "medico_id": "MED-102",
        "data_hora": data_futura.isoformat(),
        "sintomas_relatados": "Exemplo fictício",
    }


def test_agendar_consulta(cliente, dados_consulta):
    resposta = cliente.post(
        "/api/v1/consultas",
        json=dados_consulta,
    )

    assert resposta.status_code == 201

    corpo = resposta.json()

    assert corpo["status"] == "AGENDADA"
    assert corpo["paciente_nome"] == "Maria"
    assert corpo["id_consulta"].startswith("CNS-")

    assert set(corpo) == {
        "id_consulta",
        "paciente_nome",
        "medico_nome",
        "especialidade",
        "data_hora",
        "link_sala_virtual",
        "status",
    }


def test_impedir_horario_duplicado(cliente, dados_consulta):
    primeira = cliente.post(
        "/api/v1/consultas",
        json=dados_consulta,
    )

    assert primeira.status_code == 201

    outro_paciente = dados_consulta.copy()
    outro_paciente["paciente_cpf"] = "987.654.321-00"
    outro_paciente["paciente_nome"] = "João"

    segunda = cliente.post(
        "/api/v1/consultas",
        json=outro_paciente,
    )

    assert segunda.status_code == 409

    corpo = segunda.json()

    assert corpo["codigo_erro"] == "HORARIO_INDISPONIVEL"
    assert set(corpo) == {
        "codigo_erro",
        "mensagem",
        "timestamp",
    }


def test_cancelar_e_liberar_horario(cliente, dados_consulta):
    criacao = cliente.post(
        "/api/v1/consultas",
        json=dados_consulta,
    )

    assert criacao.status_code == 201

    id_consulta = criacao.json()["id_consulta"]

    cancelamento = cliente.delete(
        f"/api/v1/consultas/{id_consulta}"
    )

    assert cancelamento.status_code == 200
    assert cancelamento.json() == {
        "mensagem": "Consulta cancelada com sucesso.",
        "id_consulta": id_consulta,
    }

    historico = cliente.get(
        "/api/v1/consultas/paciente/123.456.789-00"
    )

    assert historico.status_code == 200
    assert historico.json()[0]["status"] == "CANCELADA"

    novo_agendamento = cliente.post(
        "/api/v1/consultas",
        json=dados_consulta,
    )

    assert novo_agendamento.status_code == 201


def test_impedir_cancelamento_de_realizada(
    cliente,
    dados_consulta,
):
    criacao = cliente.post(
        "/api/v1/consultas",
        json=dados_consulta,
    )

    assert criacao.status_code == 201

    id_consulta = criacao.json()["id_consulta"]

    # Preparação interna exclusiva deste teste.
    consultas[id_consulta]["status"] = "REALIZADA"

    resposta = cliente.delete(
        f"/api/v1/consultas/{id_consulta}"
    )

    assert resposta.status_code == 400
    assert resposta.json()["codigo_erro"] == "CONSULTA_JA_REALIZADA"

    assert consultas[id_consulta]["status"] == "REALIZADA"