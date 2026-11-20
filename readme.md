# MedCare API

Projeto da disciplina Computação em Nuvem e Arquitetura Orientada a Serviços.

Domínio 2: Saúde & Telemedicina.
Prática 3 — Marco 1.

## Integrantes

- Anderson Barros
- Caio Pantoja
- Gabriela Sousa

## Objetivo

Desenvolver uma API RESTful para listar médicos, agendar consultas
virtuais, consultar agendamentos de pacientes e cancelar consultas.

## Tecnologias

- Python 3.12
- FastAPI
- Pydantic
- Uvicorn
- Pytest
- HTTPX
- Postman

## Estrutura do projeto

```text
medcare-api/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── schemas.py
│   ├── services.py
│   └── database.py
├── tests/
│   └── test_consultas.py
├── requirements.txt
├── requirements-dev.txt
├── MedCare-API-Collection.postman_collection.json
└── README.md
```

### Responsabilidades das camadas

- `main.py`: configuração da aplicação, rotas HTTP e tratamento de erros.
- `schemas.py`: DTOs de entrada, saída e erros padronizados.
- `services.py`: regras de negócio.
- `database.py`: armazenamento dos médicos e consultas em memória.
- `tests/`: testes automatizados.

## Como executar no Windows

É necessário ter Python 3.12 instalado.

Abra o terminal na pasta principal do projeto.

### Criar o ambiente virtual

```powershell
py -m venv .venv
```

### Instalar as dependências

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

### Iniciar o servidor

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

A documentação Swagger estará disponível em:

http://127.0.0.1:8000/docs

O documento OpenAPI estará disponível em:

http://127.0.0.1:8000/openapi.json

Para encerrar o servidor, pressione Ctrl + C no terminal.

## Endpoints

| Método | Rota | Finalidade |
|---|---|---|
| GET | `/api/v1/medicos` | Listar médicos |
| POST | `/api/v1/consultas` | Agendar consulta |
| GET | `/api/v1/consultas/paciente/{cpf}` | Consultar agendamentos do paciente |
| DELETE | `/api/v1/consultas/{id_consulta}` | Cancelar consulta |

A listagem de médicos aceita o parâmetro opcional `especialidade`.

Exemplo:

```text
/api/v1/medicos?especialidade=CARDIOLOGIA
```

## Exemplo de agendamento

Envie um POST para `/api/v1/consultas` com um JSON como:

```json
{
  "paciente_cpf": "123.456.789-00",
  "paciente_nome": "Maria",
  "medico_id": "MED-102",
  "data_hora": "2030-12-21T10:00:00-03:00",
  "sintomas_relatados": "Exemplo fictício para a atividade"
}
```

A data deve estar no futuro no momento da execução.

## Regras de negócio

- A data e a hora da consulta devem ser futuras.
- A data deve incluir um fuso horário, como `-03:00` ou `Z`.
- O médico informado deve existir.
- Não é permitido reservar o mesmo médico no mesmo instante
  de início de outra consulta não cancelada.
- Uma consulta realizada não pode ser cancelada.
- O cancelamento preserva a consulta no histórico e libera o horário.
- Repetir o cancelamento mantém a consulta cancelada e retorna 200.
- Buscar um CPF sem agendamentos retorna 404.

O CPF é validado pelo formato `XXX.XXX.XXX-XX`, sem cálculo
dos dígitos verificadores.

## Respostas HTTP

- `200`: consulta de dados ou cancelamento concluído.
- `201`: agendamento criado.
- `400`: dados inválidos ou regra de negócio violada.
- `404`: recurso não encontrado ou paciente sem agendamentos.
- `409`: médico ocupado no horário solicitado.

Os erros de validação e de negócio seguem o formato:

```json
{
  "codigo_erro": "MEDICO_NAO_ENCONTRADO",
  "mensagem": "O médico informado não existe.",
  "timestamp": "2026-11-19T15:00:00Z"
}
```

O timestamp é gerado no momento do erro.

## Testes automatizados com pytest

Execute na pasta principal:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Os quatro testes verificam:

1. Criação da consulta e campos da resposta.
2. Bloqueio de agendamento duplicado.
3. Cancelamento, preservação do histórico e liberação do horário.
4. Bloqueio do cancelamento de consulta realizada.

O estado REALIZADA é preparado internamente pelo teste, pois
a ficha não define um endpoint para realizar consultas.

## Testes no Postman

1. Inicie o servidor local.
2. Importe `MedCare-API-Collection.postman_collection.json`.
3. Abra o Collection Runner.
4. Execute uma iteração na seguinte ordem:

```text
01 → 02 → 03 → 04 → 08 → 05 → 06 → 07 → 09 → 10 → 11
```

A requisição 03 gera uma data futura e salva o ID da consulta
nas variáveis da coleção.

A requisição 08 testa o conflito antes que a requisição 05
cancele a consulta.

A coleção possui 11 requisições e 18 testes.
Na execução de validação, todos os 18 testes passaram.

## Observações

- As consultas são armazenadas em memória e são perdidas
  quando a aplicação reinicia.
- Alterar o código com `--reload` também pode reiniciar a aplicação.
- A URL da sala virtual é demonstrativa e não cria uma
  videoconferência real.
- A aplicação não utiliza sessões de usuário: cada requisição
  fornece os parâmetros necessários para seu processamento.
- Esta implementação corresponde ao Marco 1. Autenticação,
  CORS, Docker e publicação em nuvem pertencem ao Marco 2.