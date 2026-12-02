from django.shortcuts import render

from .models import Partida


def vista_ranking(request):
    top_partidas = Partida.objects.order_by("-puntaje", "-fecha")[:10]
    return render(request, "backend/ranking.html", {"partidas": top_partidas})
