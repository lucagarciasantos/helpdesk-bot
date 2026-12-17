from datetime import timedelta

import pytest
from rest_framework.test import APIClient

from chamados.models import Chamado


@pytest.mark.django_db
def test_calculo_sla_por_prioridade():
    casos = [
        (Chamado.Prioridade.CRITICA, 2),
        (Chamado.Prioridade.ALTA, 8),
        (Chamado.Prioridade.MEDIA, 24),
        (Chamado.Prioridade.BAIXA, 72),
    ]

    for prioridade, horas in casos:
        chamado = Chamado.objects.create(
            titulo=f"Chamado {prioridade}",
            descricao="Teste de cálculo de SLA",
            prioridade=prioridade,
        )
        diferenca = chamado.prazo_sla - chamado.criado_em
        assert abs(diferenca - timedelta(hours=horas)) < timedelta(seconds=5)


@pytest.mark.django_db
def test_criar_chamado_pela_api():
    client = APIClient()
    payload = {
        "titulo": "Impressora sem conexão",
        "descricao": "Não imprime no 2º andar",
        "prioridade": "alta",
    }

    response = client.post("/api/chamados/", payload, format="json")

    assert response.status_code == 201
    dados = response.json()
    assert dados["id"] is not None
    assert dados["titulo"] == "Impressora sem conexão"
    assert dados["descricao"] == "Não imprime no 2º andar"
    assert dados["status"] == "aberto"
    assert dados["prioridade"] == "alta"
    assert dados["criado_em"] is not None
    assert dados["prazo_sla"] is not None


@pytest.mark.django_db
def test_webhook_abrir_chamado():
    client = APIClient()
    payload = {
        "queryResult": {
            "intent": {"displayName": "abrir_chamado"},
            "parameters": {
                "titulo": "VPN fora do ar",
                "descricao": "Sem acesso remoto",
                "prioridade": "critica",
            },
        }
    }

    response = client.post("/api/webhook/", payload, format="json")

    assert response.status_code == 200
    assert Chamado.objects.count() == 1
    chamado = Chamado.objects.first()
    assert chamado.titulo == "VPN fora do ar"
    assert chamado.prioridade == Chamado.Prioridade.CRITICA
    assert f"Chamado #{chamado.id} aberto com sucesso!" in response.json()["fulfillmentText"]


@pytest.mark.django_db
def test_webhook_consultar_status():
    chamado = Chamado.objects.create(
        titulo="Erro no ERP",
        descricao="Tela trava ao gerar relatório",
        status=Chamado.Status.EM_ANDAMENTO,
        prioridade=Chamado.Prioridade.ALTA,
    )
    client = APIClient()
    payload = {
        "queryResult": {
            "intent": {"displayName": "consultar_status"},
            "parameters": {"chamado_id": chamado.id},
        }
    }

    response = client.post("/api/webhook/", payload, format="json")

    assert response.status_code == 200
    texto = response.json()["fulfillmentText"]
    assert "Erro no ERP" in texto
    assert "Em andamento" in texto


def test_webhook_resetar_senha():
    client = APIClient()
    payload = {
        "queryResult": {
            "intent": {"displayName": "resetar_senha"},
            "parameters": {"email": "luca@empresa.com"},
        }
    }

    response = client.post("/api/webhook/", payload, format="json")

    assert response.status_code == 200
    assert "luca@empresa.com" in response.json()["fulfillmentText"]


def test_webhook_intencao_desconhecida_usa_llm(monkeypatch):
    monkeypatch.setattr(
        "chamados.views.responder_com_llm",
        lambda mensagem: f"Resposta simulada para: {mensagem}",
    )
    client = APIClient()
    payload = {
        "queryResult": {
            "queryText": "Como configurar a VPN no Windows?",
            "intent": {"displayName": "Default Fallback Intent"},
            "parameters": {},
        }
    }

    response = client.post("/api/webhook/", payload, format="json")

    assert response.status_code == 200
    assert (
        response.json()["fulfillmentText"]
        == "Resposta simulada para: Como configurar a VPN no Windows?"
    )


def test_webhook_intencao_desconhecida_sem_api_key_usa_fallback(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = APIClient()
    payload = {
        "queryResult": {
            "queryText": "Como configurar a VPN no Windows?",
            "intent": {"displayName": "Default Fallback Intent"},
            "parameters": {},
        }
    }

    response = client.post("/api/webhook/", payload, format="json")

    assert response.status_code == 200
    assert (
        response.json()["fulfillmentText"]
        == "Desculpe, não entendi sua solicitação. "
        "Posso abrir um chamado, consultar status ou resetar sua senha."
    )
