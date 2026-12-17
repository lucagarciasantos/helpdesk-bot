# helpdesk-bot

Backend de suporte técnico (helpdesk) desenvolvido com **Django**, **Django REST Framework** e **pytest-django**, combinando gestão de chamados, cálculo automático de SLA por prioridade, painel administrativo pronto e webhook compatível com **Dialogflow**.

---

## 1. O problema e a solução

Equipes de suporte recebem solicitações repetitivas (abrir chamados, consultar andamento, redefinir senha) e precisam garantir prazos claros de atendimento sem depender de cálculo manual ou risco de alteração indevida pelo cliente.

O **helpdesk-bot** resolve isso em um único backend enxuto:

- **Cálculo automático de SLA**: ao criar um `Chamado`, o `prazo_sla` é calculado automaticamente no model conforme a prioridade (`critica` = 2h, `alta` = 8h, `media` = 24h, `baixa` = 72h), utilizando datas timezone-aware (`America/Sao_Paulo`).
- **Proteção na API**: `id`, `criado_em` e `prazo_sla` são `read_only_fields` no serializer, impedindo que clientes da API manipulem o prazo de SLA.
- **Painel administrativo pronto**: `/admin/` configurado com listagem de colunas-chave, busca por título/descrição, filtros automáticos por `status` e `prioridade` e `criado_em` somente leitura.
- **Atendimento automatizado via bot**: endpoint `/api/webhook/` pronto para receber o payload padrão de fulfillment do Dialogflow e responder com `fulfillmentText`.

**Stack:** Python 3.13 · Django 6.1 · Django REST Framework · pytest-django · SQLite

---

## 2. Como rodar localmente

**Pré-requisito:** Python 3.12+ (testado em Python 3.13).

```bash
# 1. Clone o repositório e acesse a pasta
git clone https://github.com/lucagarciasantos/helpdesk-bot.git
cd helpdesk-bot
```

Crie e ative o ambiente virtual conforme o sistema operacional:

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

Instale as dependências, prepare o banco e suba o servidor:

```bash
# 3. Instale as dependências
pip install -r requirements.txt

# 4. Aplique as migrations
python manage.py migrate

# 5. Crie um superusuário para acessar o /admin/
python manage.py createsuperuser

# 6. Inicie o servidor local
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/admin/` (painel administrativo) ou `http://127.0.0.1:8000/api/chamados/` (Browsable API do DRF).

Para rodar a suíte de testes automatizados (usa banco temporário em memória, sem alterar o `db.sqlite3`):

```bash
pytest -v
```

### Rodar com Docker

```bash
docker build -t helpdesk-bot .
docker run -p 8000:8000 helpdesk-bot
```

*(Para habilitar o fallback com Gemini dentro do container, passe `-e GEMINI_API_KEY=sua_chave` no `docker run`.)*

### Configurar `GEMINI_API_KEY` (opcional)

Quando o webhook `/api/webhook/` recebe uma intenção desconhecida, ele tenta responder a pergunta (`queryText`) usando o modelo `gemini-2.5-flash` via `google-genai`. A variável é opcional — sem ela (ou em caso de falha na API), o bot responde com a mensagem padrão sem quebrar:

```powershell
# Windows (PowerShell)
$env:GEMINI_API_KEY = "sua_chave_aqui"
```

```bash
# Linux / macOS
export GEMINI_API_KEY="sua_chave_aqui"
```

---

## 3. Endpoints principais

| Endpoint | Métodos | Descrição |
| --- | --- | --- |
| `/admin/` | `GET`, `POST` | Painel administrativo Django para gerenciar chamados (filtros por `status` e `prioridade`, busca por `titulo` e `descricao`). |
| `/api/chamados/` | `GET`, `POST` | Lista chamados (suporta filtros `?status=` e `?prioridade=`) ou cria um novo chamado com cálculo automático de SLA (`201 Created`). |
| `/api/chamados/<id>/` | `GET`, `PUT`, `PATCH`, `DELETE` | Consulta, atualiza ou remove um chamado específico. |
| `/api/webhook/` | `POST` | Webhook de fulfillment compatível com Dialogflow (`abrir_chamado`, `consultar_status` e `resetar_senha`). |

Valores aceitos nos filtros e na criação:
- `status`: `aberto` *(padrão)*, `em_andamento`, `resolvido`
- `prioridade`: `baixa`, `media` *(padrão)*, `alta`, `critica`

---

## 4. Exemplos de JSON do Webhook (`/api/webhook/`)

### Intenção `abrir_chamado`

**Entrada (`POST /api/webhook/`):**

```json
{
  "queryResult": {
    "intent": {
      "displayName": "abrir_chamado"
    },
    "parameters": {
      "titulo": "VPN fora do ar",
      "descricao": "Sem acesso remoto",
      "prioridade": "critica"
    }
  }
}
```

**Saída (`200 OK`):**

```json
{
  "fulfillmentText": "Chamado #1 aberto com sucesso! Prazo SLA: 16/12/2026 16:00."
}
```

*(Caso `titulo`, `descricao` ou `prioridade` venham vazios ou inválidos, a view aplica defaults seguros: `"Chamado via bot"`, `"Aberto pelo assistente"` e prioridade `"media"`.)*

### Demais intenções suportadas

- **`consultar_status`**: recebe `chamado_id` (ou `id`) em `parameters` e retorna `"Chamado #<id> (<titulo>) está com status: <Status>."` (ou uma mensagem amigável em `200 OK` se o ID não existir).
- **`resetar_senha`**: recebe `email` (ou `usuario`) em `parameters` e retorna `"Enviamos um link de redefinição de senha para <destino>."` (ou solicita o e-mail caso venha vazio).
- **Outras intenções**: se `GEMINI_API_KEY` estiver definida, tenta responder `queryText` via Gemini (`gemini-2.5-flash`); caso contrário (ou em erro), retorna a mensagem padrão de ajuda (`200 OK`).

---

## 5. Comparação: Django + DRF vs. FastAPI

| Critério | Django + DRF (este projeto) | FastAPI |
| --- | --- | --- |
| **ORM e Migrations** | Integrados de fábrica (`models.py`, `makemigrations`, `migrate`). | Não inclusos; normalmente combinados com SQLAlchemy/SQLModel + Alembic. |
| **Painel Admin** | Pronto em minutos com `ModelAdmin`, filtros e busca. | Não possui nativamente; exige frontend separado ou biblioteca externa. |
| **Validação / Serialização** | `ModelSerializer` deriva regras diretamente do Model Django. | **Pydantic** com type hints nativos do Python. |
| **Documentação interativa** | Browsable API nativa do DRF (Swagger via `drf-spectacular`). | OpenAPI / Swagger UI (`/docs`) e ReDoc gerados automaticamente. |
| **Concorrência / Async** | Tradicionalmente síncrono (suporte crescente a async). | `async`/`await` nativo sobre ASGI (Starlette/Uvicorn), muito leve. |
| **Setup inicial** | Mais opinativo ("baterias inclusas"), menos decisões de arquitetura no início. | Minimalista e flexível; você escolhe cada peça da stack. |

**Quando escolher cada um?** O **Django + DRF** brilha em aplicações de negócio e backoffice (como sistemas de helpdesk, CRM e painéis internos) onde ORM maduro, migrations, autenticação e Django Admin reduzem muito o tempo de entrega. Já o **FastAPI** tende a ser a melhor escolha para microsserviços enxutos, APIs com alta concorrência I/O-bound, integrações/gateways de IA ou projetos que priorizam performance assíncrona e contratos OpenAPI/Pydantic desde o início.

---

## 6. Configuração para produção

Em produção, as configurações sensíveis devem ser definidas via variáveis de ambiente (use o arquivo `.env.example` como referência e mantenha o `.env` fora do versionamento):

- `DJANGO_SECRET_KEY`: chave criptográfica única e forte da aplicação. **Atenção:** a chave padrão presente nos commits iniciais do histórico do Git era exclusivamente para desenvolvimento local e nunca deve ser usada em produção.
- `DJANGO_DEBUG`: deve ser definida como `False` em produção (o modo `DEBUG` só é ativado quando o valor exato é `"True"`).
- `DJANGO_ALLOWED_HOSTS`: lista de domínios/IPs autorizados, separados por vírgula (ex.: `api.seudominio.com,seudominio.com`).

---

## 7. Próximos passos

- **Autenticação na API**: proteger `/api/chamados/` com autenticação (por exemplo, `TokenAuthentication` do DRF ou JWT) e permissões por perfil.
- **Segurança no webhook do Dialogflow**: validar um token secreto enviado em header HTTP pela integração do Dialogflow antes de processar requisições em `/api/webhook/`.
