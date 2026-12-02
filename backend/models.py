from django.db import models


class Partida(models.Model):
    """Guarda el resultado de cada partid"""

    jugador = models.CharField(max_length=50)
    puntaje = models.IntegerField()
    oleada = models.IntegerField()
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-puntaje", "-fecha"]

    def __str__(self):
        return f"{self.jugador} - {self.puntaje} pts (Oleada {self.oleada})"
