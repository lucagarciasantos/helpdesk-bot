from datetime import timedelta

from django.db import models
from django.utils import timezone


class Chamado(models.Model):
    class Status(models.TextChoices):
        ABERTO = "aberto", "Aberto"
        EM_ANDAMENTO = "em_andamento", "Em andamento"
        RESOLVIDO = "resolvido", "Resolvido"

    class Prioridade(models.TextChoices):
        BAIXA = "baixa", "Baixa"
        MEDIA = "media", "Média"
        ALTA = "alta", "Alta"
        CRITICA = "critica", "Crítica"

    SLA_HORAS = {
        Prioridade.CRITICA: 2,
        Prioridade.ALTA: 8,
        Prioridade.MEDIA: 24,
        Prioridade.BAIXA: 72,
    }

    titulo = models.CharField(max_length=200)
    descricao = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ABERTO,
    )
    prioridade = models.CharField(
        max_length=20,
        choices=Prioridade.choices,
        default=Prioridade.MEDIA,
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    prazo_sla = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"[{self.get_prioridade_display()}] {self.titulo} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if self._state.adding and self.prazo_sla is None:
            horas = self.SLA_HORAS.get(self.prioridade)
            if horas is not None:
                referencia = self.criado_em or timezone.now()
                self.prazo_sla = referencia + timedelta(hours=horas)
        super().save(*args, **kwargs)
