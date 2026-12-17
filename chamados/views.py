from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .llm import responder_com_llm
from .models import Chamado
from .serializers import ChamadoSerializer


class ChamadoViewSet(viewsets.ModelViewSet):
    queryset = Chamado.objects.all()
    serializer_class = ChamadoSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.request.query_params.get("status")
        prioridade = self.request.query_params.get("prioridade")

        if status:
            queryset = queryset.filter(status=status)
        if prioridade:
            queryset = queryset.filter(prioridade=prioridade)

        return queryset


@api_view(["POST"])
def dialogflow_webhook(request):
    data = request.data if isinstance(request.data, dict) else {}
    raw_query_result = data.get("queryResult")
    query_result = raw_query_result if isinstance(raw_query_result, dict) else {}

    raw_intent = query_result.get("intent")
    display_name = raw_intent.get("displayName") if isinstance(raw_intent, dict) else ""
    intent = display_name if isinstance(display_name, str) else ""

    raw_params = query_result.get("parameters")
    params = raw_params if isinstance(raw_params, dict) else {}

    if intent == "abrir_chamado":
        titulo = params.get("titulo") or "Chamado via bot"
        descricao = params.get("descricao") or "Aberto pelo assistente"
        prioridade = str(params.get("prioridade") or "").lower()
        if prioridade not in Chamado.Prioridade.values:
            prioridade = Chamado.Prioridade.MEDIA

        chamado = Chamado.objects.create(
            titulo=titulo,
            descricao=descricao,
            prioridade=prioridade,
        )
        prazo_local = timezone.localtime(chamado.prazo_sla)
        return Response(
            {
                "fulfillmentText": (
                    f"Chamado #{chamado.id} aberto com sucesso! "
                    f"Prazo SLA: {prazo_local:%d/%m/%Y %H:%M}."
                )
            }
        )

    elif intent == "consultar_status":
        chamado_id = params.get("chamado_id") or params.get("id")
        chamado = None
        if chamado_id is not None and chamado_id != "":
            try:
                chamado = Chamado.objects.filter(id=int(chamado_id)).first()
            except (TypeError, ValueError, OverflowError):
                chamado = None

        if chamado:
            return Response(
                {
                    "fulfillmentText": (
                        f"Chamado #{chamado.id} ({chamado.titulo}) "
                        f"está com status: {chamado.get_status_display()}."
                    )
                }
            )
        return Response(
            {
                "fulfillmentText": (
                    "Chamado não encontrado. Verifique o número informado e tente novamente."
                )
            }
        )

    elif intent == "resetar_senha":
        destino = params.get("email") or params.get("usuario")
        if destino:
            return Response(
                {
                    "fulfillmentText": (
                        f"Enviamos um link de redefinição de senha para {destino}."
                    )
                }
            )
        return Response(
            {
                "fulfillmentText": (
                    "Por favor, informe seu e-mail para enviarmos o link de redefinição de senha."
                )
            }
        )

    else:
        raw_query_text = query_result.get("queryText")
        query_text = raw_query_text if isinstance(raw_query_text, str) else ""
        resposta_llm = responder_com_llm(query_text)
        if resposta_llm:
            return Response({"fulfillmentText": resposta_llm})

        return Response(
            {
                "fulfillmentText": (
                    "Desculpe, não entendi sua solicitação. "
                    "Posso abrir um chamado, consultar status ou resetar sua senha."
                )
            }
        )
