from rest_framework import serializers

from .models import Chamado


class ChamadoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chamado
        fields = [
            "id",
            "titulo",
            "descricao",
            "status",
            "prioridade",
            "criado_em",
            "prazo_sla",
        ]
        read_only_fields = ["id", "criado_em", "prazo_sla"]
