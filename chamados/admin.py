from django.contrib import admin

from .models import Chamado


@admin.register(Chamado)
class ChamadoAdmin(admin.ModelAdmin):
    list_display = ("id", "titulo", "status", "prioridade", "criado_em", "prazo_sla")
    list_filter = ("status", "prioridade")
    search_fields = ("titulo", "descricao")
    readonly_fields = ("criado_em",)
