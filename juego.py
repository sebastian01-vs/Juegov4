import math
import os
import random

import cv2
import django
import numpy as np

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from backend.models import Partida  # noqa: E402
from colisiones import (  # noqa: E402
    generar_posicion_libre,
    hay_colision,
    hay_colision_circulo,
)

ANCHO = 1000
ALTO = 550
ALTO_HUD = 55
NOMBRE_VENTANA = "Mini-Tanke"


BOTON_SALIR = (ANCHO - 105, 10, 90, 35)


MUROS = [
    (180, 145, 140, 40),
    (680, 145, 140, 40),
    (180, 400, 140, 40),
    (680, 400, 140, 40),
]


COLOR_FONDO = (238, 238, 238)
COLOR_GRILLA = (218, 218, 218)
COLOR_HUD = (45, 45, 55)
COLOR_BLANCO = (255, 255, 255)
COLOR_NEGRO = (25, 25, 25)
COLOR_TEXTO_SUAVE = (210, 210, 210)

COLOR_MURO = (130, 130, 140)
COLOR_BORDE_MURO = (85, 85, 95)

COLOR_JUGADOR = (225, 155, 35)
COLOR_BORDE_JUGADOR = (160, 100, 15)
COLOR_CANON = (115, 115, 125)

COLOR_PERSEGUIDOR = (60, 75, 225)
COLOR_BORDE_PERSEGUIDOR = (35, 45, 155)
COLOR_TIRADOR = (195, 65, 165)
COLOR_BORDE_TIRADOR = (130, 35, 105)

COLOR_BALA_JUGADOR = (220, 130, 20)
COLOR_BALA_ENEMIGO = (50, 50, 220)

COLOR_BOTIQUIN = (70, 180, 70)
COLOR_BORDE_BOTIQUIN = (40, 120, 40)
COLOR_MEJORA = (30, 210, 250)
COLOR_ROJO_BOTON = (65, 65, 205)


class Jugador:
    """Representa el tanque controlado por el jugador."""

    def __init__(self):
        self.x = ANCHO / 2
        self.y = ALTO_HUD + (ALTO - ALTO_HUD) / 2
        self.radio = 20
        self.velocidad = 4.5
        self.dx = 0
        self.dy = 0
        self.angulo = 0.0
        self.vida_max = 100
        self.vida = 100
        self.invulnerable = 0
        self.cooldown_disparo = 0
        self.tiempo_disparo_rapido = 0.0

    def mover(self, muros):
        nuevo_x = self.x + self.dx * self.velocidad
        choca_x = (nuevo_x - self.radio < 0) or (nuevo_x + self.radio > ANCHO)
        if not choca_x:
            for mx, my, mw, mh in muros:
                if hay_colision(
                    nuevo_x - self.radio,
                    self.y - self.radio,
                    self.radio * 2,
                    self.radio * 2,
                    mx,
                    my,
                    mw,
                    mh,
                ):
                    choca_x = True
                    break
        if not choca_x:
            self.x = nuevo_x


        nuevo_y = self.y + self.dy * self.velocidad
        choca_y = (nuevo_y - self.radio < ALTO_HUD) or (nuevo_y + self.radio > ALTO)
        if not choca_y:
            for mx, my, mw, mh in muros:
                if hay_colision(
                    self.x - self.radio,
                    nuevo_y - self.radio,
                    self.radio * 2,
                    self.radio * 2,
                    mx,
                    my,
                    mw,
                    mh,
                ):
                    choca_y = True
                    break
        if not choca_y:
            self.y = nuevo_y

    def apuntar_hacia(self, mouse_x, mouse_y):
        self.angulo = math.atan2(mouse_y - self.y, mouse_x - self.x)

    def recibir_danio(self, cantidad):

        if self.invulnerable == 0:
            self.vida = max(0, self.vida - cantidad)
            self.invulnerable = 45  # Aproximadamente 0.9 segundos

    def actualizar_timers(self):
        if self.invulnerable > 0:
            self.invulnerable -= 1
        if self.cooldown_disparo > 0:
            self.cooldown_disparo -= 1
        if self.tiempo_disparo_rapido > 0:
            self.tiempo_disparo_rapido = max(0.0, self.tiempo_disparo_rapido - 0.02)

    def dibujar(self, lienzo):
        if self.invulnerable > 0 and (self.invulnerable // 4) % 2 == 0:
            return

        cx, cy = int(self.x), int(self.y)
        largo_canon = 30
        fin_x = int(cx + math.cos(self.angulo) * largo_canon)
        fin_y = int(cy + math.sin(self.angulo) * largo_canon)

        # Canon
        cv2.line(lienzo, (cx, cy), (fin_x, fin_y), COLOR_NEGRO, 12)
        cv2.line(lienzo, (cx, cy), (fin_x, fin_y), COLOR_CANON, 8)

        # Cuerpo circular del tanque
        cv2.circle(lienzo, (cx, cy), self.radio, COLOR_JUGADOR, -1)
        cv2.circle(lienzo, (cx, cy), self.radio, COLOR_BORDE_JUGADOR, 3)


class Enemigo:

    def __init__(self, x, y, tipo, extra_vel=0.0):
        self.x = x
        self.y = y
        self.tipo = tipo  
        self.radio = 18
        self.angulo = 0.0

        if tipo == "perseguidor":
            self.velocidad = 2.0 + extra_vel
            self.vida_max = 40
            self.vida = 40
            self.puntos = 100
            self.color = COLOR_PERSEGUIDOR
            self.color_borde = COLOR_BORDE_PERSEGUIDOR
        else:
            self.velocidad = 1.4 + extra_vel * 0.7
            self.vida_max = 60
            self.vida = 60
            self.puntos = 150
            self.color = COLOR_TIRADOR
            self.color_borde = COLOR_BORDE_TIRADOR

        self.cooldown_disparo = random.randint(45, 95)

    def actualizar(self, jugador, muros, balas_enemigas):
        dx = jugador.x - self.x
        dy = jugador.y - self.y
        distancia = math.sqrt(dx * dx + dy * dy)
        self.angulo = math.atan2(dy, dx)


        debe_moverse = True
        if self.tipo == "tirador" and distancia < 190:
            debe_moverse = False

        if debe_moverse and distancia > 1:
            paso_x = (dx / distancia) * self.velocidad
            paso_y = (dy / distancia) * self.velocidad
            nuevo_x = self.x + paso_x
            choca_x = (nuevo_x - self.radio < 0) or (nuevo_x + self.radio > ANCHO)
            if not choca_x:
                for mx, my, mw, mh in muros:
                    if hay_colision(
                        nuevo_x - self.radio,
                        self.y - self.radio,
                        self.radio * 2,
                        self.radio * 2,
                        mx,
                        my,
                        mw,
                        mh,
                    ):
                        choca_x = True
                        break
            if not choca_x:
                self.x = nuevo_x


            nuevo_y = self.y + paso_y
            choca_y = (nuevo_y - self.radio < ALTO_HUD) or (nuevo_y + self.radio > ALTO)
            if not choca_y:
                for mx, my, mw, mh in muros:
                    if hay_colision(
                        self.x - self.radio,
                        nuevo_y - self.radio,
                        self.radio * 2,
                        self.radio * 2,
                        mx,
                        my,
                        mw,
                        mh,
                    ):
                        choca_y = True
                        break
            if not choca_y:
                self.y = nuevo_y


        if self.tipo == "tirador":
            if self.cooldown_disparo > 0:
                self.cooldown_disparo -= 1
            else:
                vel_bala = 4.2
                bx = self.x + math.cos(self.angulo) * (self.radio + 6)
                by = self.y + math.sin(self.angulo) * (self.radio + 6)
                vx = math.cos(self.angulo) * vel_bala
                vy = math.sin(self.angulo) * vel_bala
                balas_enemigas.append(Bala(bx, by, vx, vy, 5, COLOR_BALA_ENEMIGO, 15))
                self.cooldown_disparo = 95

    def dibujar(self, lienzo):

        cx, cy = int(self.x), int(self.y)

        if self.tipo == "tirador":
            fin_x = int(cx + math.cos(self.angulo) * 26)
            fin_y = int(cy + math.sin(self.angulo) * 26)
            cv2.line(lienzo, (cx, cy), (fin_x, fin_y), COLOR_NEGRO, 9)
            cv2.line(lienzo, (cx, cy), (fin_x, fin_y), COLOR_CANON, 5)

        cv2.circle(lienzo, (cx, cy), self.radio, self.color, -1)
        cv2.circle(lienzo, (cx, cy), self.radio, self.color_borde, 3)


        if self.vida < self.vida_max:
            ancho_barra = 34
            x_barra = cx - ancho_barra // 2
            y_barra = cy - self.radio - 10
            cv2.rectangle(
                lienzo,
                (x_barra, y_barra),
                (x_barra + ancho_barra, y_barra + 5),
                (80, 80, 80),
                -1,
            )
            relleno = int(ancho_barra * (self.vida / self.vida_max))
            cv2.rectangle(
                lienzo,
                (x_barra, y_barra),
                (x_barra + relleno, y_barra + 5),
                (60, 210, 80),
                -1,
            )


class Bala:

    def __init__(self, x, y, vx, vy, radio, color, danio):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radio = radio
        self.color = color
        self.danio = danio

    def mover(self):
        self.x += self.vx
        self.y += self.vy

    def choca_borde_o_muro(self, muros):

        if (
            self.x - self.radio < 0
            or self.x + self.radio > ANCHO
            or self.y - self.radio < ALTO_HUD
            or self.y + self.radio > ALTO
        ):
            return True

        for mx, my, mw, mh in muros:
            if hay_colision(
                self.x - self.radio,
                self.y - self.radio,
                self.radio * 2,
                self.radio * 2,
                mx,
                my,
                mw,
                mh,
            ):
                return True
        return False

    def dibujar(self, lienzo):
        cv2.circle(lienzo, (int(self.x), int(self.y)), self.radio, self.color, -1)
        cv2.circle(lienzo, (int(self.x), int(self.y)), self.radio, COLOR_NEGRO, 1)


class Botiquin:

    def __init__(self, x, y):
        self.x = x  # Centro X
        self.y = y  # Centro Y
        self.tam = 24
        self.curacion = 25

    def dibujar(self, lienzo):
        mitad = self.tam // 2
        x1 = int(self.x - mitad)
        y1 = int(self.y - mitad)
        x2 = int(self.x + mitad)
        y2 = int(self.y + mitad)

        cv2.rectangle(lienzo, (x1, y1), (x2, y2), COLOR_BOTIQUIN, -1)
        cv2.rectangle(lienzo, (x1, y1), (x2, y2), COLOR_BORDE_BOTIQUIN, 2)

        # Cruz blanca en el centro
        cx, cy = int(self.x), int(self.y)
        cv2.line(lienzo, (cx - 6, cy), (cx + 6, cy), COLOR_BLANCO, 3)
        cv2.line(lienzo, (cx, cy - 6), (cx, cy + 6), COLOR_BLANCO, 3)


class MejoraDisparo:

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.tam = 24
        self.duracion = 6.0

    def dibujar(self, lienzo):
        mitad = self.tam // 2
        x1 = int(self.x - mitad)
        y1 = int(self.y - mitad)
        x2 = int(self.x + mitad)
        y2 = int(self.y + mitad)

        cv2.rectangle(lienzo, (x1, y1), (x2, y2), COLOR_MEJORA, -1)
        cv2.rectangle(lienzo, (x1, y1), (x2, y2), COLOR_NEGRO, 2)

        cx, cy = int(self.x), int(self.y)
        cv2.line(lienzo, (cx - 5, cy - 5), (cx - 5, cy + 5), COLOR_NEGRO, 2)
        cv2.line(lienzo, (cx, cy - 6), (cx, cy + 6), COLOR_NEGRO, 2)
        cv2.line(lienzo, (cx + 5, cy - 5), (cx + 5, cy + 5), COLOR_NEGRO, 2)


def crear_oleada(numero_oleada, jugador, muros):
    enemigos = []
    total = min(3 + numero_oleada, 14)
    extra_vel = min((numero_oleada - 1) * 0.18, 2.0)


    cantidad_tiradores = max(1, total // 3)

    for i in range(total):
        tipo = "tirador" if i < cantidad_tiradores else "perseguidor"
        ex, ey = generar_posicion_libre(
            ANCHO,
            ALTO,
            ALTO_HUD,
            36,
            36,
            muros,
            jugador.x,
            jugador.y,
            distancia_min_jugador=180,
        )
        enemigos.append(Enemigo(ex, ey, tipo, extra_vel))

    return enemigos


def separar_enemigos(enemigos, muros):
    for i in range(len(enemigos)):
        for j in range(i + 1, len(enemigos)):
            e1 = enemigos[i]
            e2 = enemigos[j]
            if hay_colision_circulo(e1.x, e1.y, e1.radio, e2.x, e2.y, e2.radio):
                dx = e2.x - e1.x
                dy = e2.y - e1.y
                dist = math.sqrt(dx * dx + dy * dy)
                if dist == 0:
                    dx, dy, dist = 1.0, 0.0, 1.0
                empuje = 1.2
                nx = e2.x + (dx / dist) * empuje
                ny = e2.y + (dy / dist) * empuje

                choca = (
                    nx - e2.radio < 0
                    or nx + e2.radio > ANCHO
                    or ny - e2.radio < ALTO_HUD
                    or ny + e2.radio > ALTO
                )
                if not choca:
                    for mx, my, mw, mh in muros:
                        if hay_colision(
                            nx - e2.radio,
                            ny - e2.radio,
                            e2.radio * 2,
                            e2.radio * 2,
                            mx,
                            my,
                            mw,
                            mh,
                        ):
                            choca = True
                            break
                if not choca:
                    e2.x, e2.y = nx, ny


def crear_fondo_cuadricula():
    """Precalcula el fondo con cuadricula suave estilo Tank.io."""
    fondo = np.full((ALTO, ANCHO, 3), COLOR_FONDO, dtype=np.uint8)
    paso = 35
    for x in range(0, ANCHO, paso):
        cv2.line(fondo, (x, ALTO_HUD), (x, ALTO), COLOR_GRILLA, 1)
    for y in range(ALTO_HUD, ALTO, paso):
        cv2.line(fondo, (0, y), (ANCHO, y), COLOR_GRILLA, 1)
    return fondo


def dibujar_muros(lienzo, muros):
    for mx, my, mw, mh in muros:
        cv2.rectangle(lienzo, (mx, my), (mx + mw, my + mh), COLOR_MURO, -1)
        cv2.rectangle(lienzo, (mx, my), (mx + mw, my + mh), COLOR_BORDE_MURO, 3)


def dibujar_hud(lienzo, jugador, puntaje, oleada, nombre_jugador):
    """Dibuja la barra superior con vida, puntaje, oleada y boton Salir."""
    cv2.rectangle(lienzo, (0, 0), (ANCHO, ALTO_HUD), COLOR_HUD, -1)
    cv2.line(lienzo, (0, ALTO_HUD), (ANCHO, ALTO_HUD), COLOR_NEGRO, 2)

    # Barra de vida
    cv2.putText(
        lienzo,
        "VIDA:",
        (15, 34),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        COLOR_BLANCO,
        2,
    )
    x_barra, y_barra, ancho_barra, alto_barra = 80, 17, 170, 22
    cv2.rectangle(
        lienzo,
        (x_barra, y_barra),
        (x_barra + ancho_barra, y_barra + alto_barra),
        (80, 80, 90),
        -1,
    )
    porcentaje = jugador.vida / jugador.vida_max
    color_vida = (70, 200, 70) if porcentaje > 0.35 else (60, 60, 220)
    cv2.rectangle(
        lienzo,
        (x_barra, y_barra),
        (x_barra + int(ancho_barra * porcentaje), y_barra + alto_barra),
        color_vida,
        -1,
    )
    cv2.rectangle(
        lienzo,
        (x_barra, y_barra),
        (x_barra + ancho_barra, y_barra + alto_barra),
        COLOR_BLANCO,
        1,
    )
    cv2.putText(
        lienzo,
        f"{jugador.vida}/{jugador.vida_max}",
        (x_barra + 48, y_barra + 16),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        COLOR_BLANCO,
        1,
    )

    cv2.putText(
        lienzo,
        f"Puntaje: {puntaje}",
        (285, 34),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        COLOR_BLANCO,
        2,
    )
    cv2.putText(
        lienzo,
        f"Oleada: {oleada}",
        (485, 34),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (110, 220, 255),
        2,
    )
    cv2.putText(
        lienzo,
        f"Jugador: {nombre_jugador[:15]}",
        (640, 34),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        COLOR_TEXTO_SUAVE,
        1,
    )

    bx, by, bw, bh = BOTON_SALIR
    cv2.rectangle(lienzo, (bx, by), (bx + bw, by + bh), COLOR_ROJO_BOTON, -1)
    cv2.rectangle(lienzo, (bx, by), (bx + bw, by + bh), COLOR_BLANCO, 2)
    cv2.putText(
        lienzo,
        "Salir",
        (bx + 22, by + 23),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        COLOR_BLANCO,
        2,
    )

    if jugador.tiempo_disparo_rapido > 0:
        cv2.rectangle(lienzo, (15, ALTO_HUD + 8), (245, ALTO_HUD + 38), COLOR_HUD, -1)
        cv2.rectangle(lienzo, (15, ALTO_HUD + 8), (245, ALTO_HUD + 38), COLOR_MEJORA, 2)
        cv2.putText(
            lienzo,
            f"Disparo Rapido: {jugador.tiempo_disparo_rapido:.1f}s",
            (25, ALTO_HUD + 29),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            COLOR_MEJORA,
            2,
        )


def dibujar_pantalla_inicio(lienzo, nombre_jugador):
    overlay = lienzo.copy()
    cv2.rectangle(overlay, (170, 110), (830, 465), (35, 38, 48), -1)
    cv2.addWeighted(overlay, 0.88, lienzo, 0.12, 0, lienzo)
    cv2.rectangle(lienzo, (170, 110), (830, 465), COLOR_BLANCO, 2)

    cv2.putText(
        lienzo,
        "MINI-TANKE",
        (365, 170),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.4,
        (110, 215, 255),
        3,
    )
    cv2.putText(
        lienzo,
        f"Bienvenido, {nombre_jugador[:20]}",
        (375, 210),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        COLOR_BLANCO,
        2,
    )

    controles = [
        "W / A / S / D : Mover tanque",
        "ESPACIO       : Detener tanque",
        "Mouse         : Apuntar canon",
        "Clic izquierdo: Disparar balas",
        "Botiquin verde: Recupera +25 de vida",
        "Caja amarilla: Disparo rapido temporal",
        "ESC o boton Salir: Cerrar el juego",
    ]
    y_texto = 248
    for linea in controles:
        cv2.putText(
            lienzo,
            linea,
            (255, y_texto),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            COLOR_TEXTO_SUAVE,
            1,
        )
        y_texto += 24

    cv2.putText(
        lienzo,
        "Presiona ESPACIO para empezar",
        (295, 438),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (100, 235, 120),
        2,
    )


def dibujar_pantalla_game_over(lienzo, nombre_jugador, puntaje, oleada, top5):

    overlay = lienzo.copy()
    cv2.rectangle(overlay, (180, 90), (820, 505), (35, 35, 45), -1)
    cv2.addWeighted(overlay, 0.90, lienzo, 0.10, 0, lienzo)
    cv2.rectangle(lienzo, (180, 90), (820, 505), COLOR_BLANCO, 2)

    cv2.putText(
        lienzo,
        "GAME OVER",
        (375, 145),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.35,
        (75, 85, 240),
        3,
    )
    cv2.putText(
        lienzo,
        f"Jugador: {nombre_jugador[:18]}  |  Puntaje: {puntaje}  |  Oleada: {oleada}",
        (225, 185),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        COLOR_BLANCO,
        2,
    )

    cv2.line(lienzo, (215, 205), (785, 205), (120, 120, 135), 1)
    cv2.putText(
        lienzo,
        "TOP 5 PUNTAJES (SQLite / Django)",
        (315, 238),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.68,
        (110, 215, 255),
        2,
    )

    y_fila = 275
    for idx, p in enumerate(top5, start=1):
        texto_fila = f"{idx}. {p.jugador[:18]:<18}  -  {p.puntaje:>5} pts  (Oleada {p.oleada})"
        cv2.putText(
            lienzo,
            texto_fila,
            (235, y_fila),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            COLOR_TEXTO_SUAVE,
            1,
        )
        y_fila += 30

    cv2.putText(
        lienzo,
        "Presiona R para reiniciar o ESC para salir",
        (260, 475),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.68,
        (100, 235, 120),
        2,
    )


def pedir_nombre_jugador():

    try:
        nombre = input("Ingresa tu nombre de jugador (Enter = Jugador1): ").strip()
    except EOFError:
        nombre = ""
    if not nombre:
        return "Jugador1"
    return nombre[:50]


def main():
    nombre_jugador = pedir_nombre_jugador()
    fondo_base = crear_fondo_cuadricula()


    estado_mouse = {
        "x": ANCHO // 2,
        "y": ALTO // 2,
        "disparando": False,
        "disparo_pendiente": False,
        "click_salir": False,
    }

    def manejar_mouse(evento, x, y, flags, param):
        estado_mouse["x"] = x
        estado_mouse["y"] = y
        if evento == cv2.EVENT_LBUTTONDOWN:
            bx, by, bw, bh = BOTON_SALIR
            if hay_colision(x, y, 1, 1, bx, by, bw, bh):
                estado_mouse["click_salir"] = True
            else:
                estado_mouse["disparando"] = True
                estado_mouse["disparo_pendiente"] = True
        elif evento == cv2.EVENT_LBUTTONUP:
            estado_mouse["disparando"] = False

    cv2.namedWindow(NOMBRE_VENTANA)
    cv2.setMouseCallback(NOMBRE_VENTANA, manejar_mouse)

    def iniciar_nueva_partida():
        jug = Jugador()
        lista_enemigos = crear_oleada(1, jug, MUROS)
        return {
            "jugador": jug,
            "enemigos": lista_enemigos,
            "balas_jugador": [],
            "balas_enemigas": [],
            "botiquines": [],
            "mejoras_disparo": [],
            "puntaje": 0,
            "oleada": 1,
            "timer_botiquin": 0,
            "timer_mejora": 0,
            "intervalo_mejora": random.randint(600, 750),
            "mensaje_oleada": 60,
        }

    partida = iniciar_nueva_partida()
    estado_juego = "INICIO"  # INICIO, JUGANDO, GAME_OVER
    top5 = []

    while True:
        lienzo = fondo_base.copy()
        dibujar_muros(lienzo, MUROS)

        jugador = partida["jugador"]
        enemigos = partida["enemigos"]
        balas_jugador = partida["balas_jugador"]
        balas_enemigas = partida["balas_enemigas"]
        botiquines = partida["botiquines"]
        mejoras_disparo = partida["mejoras_disparo"]

        if estado_juego == "JUGANDO":
            jugador.apuntar_hacia(estado_mouse["x"], estado_mouse["y"])
            jugador.mover(MUROS)
            jugador.actualizar_timers()

            if (
                estado_mouse["disparando"] or estado_mouse["disparo_pendiente"]
            ) and jugador.cooldown_disparo == 0:
                vel_bala = 9.0
                bx = jugador.x + math.cos(jugador.angulo) * (jugador.radio + 8)
                by = jugador.y + math.sin(jugador.angulo) * (jugador.radio + 8)
                vx = math.cos(jugador.angulo) * vel_bala
                vy = math.sin(jugador.angulo) * vel_bala
                balas_jugador.append(Bala(bx, by, vx, vy, 5, COLOR_BALA_JUGADOR, 20))
                if jugador.tiempo_disparo_rapido > 0:
                    jugador.cooldown_disparo = 3
                else:
                    jugador.cooldown_disparo = 10
                estado_mouse["disparo_pendiente"] = False
            elif estado_mouse["disparo_pendiente"] and not estado_mouse["disparando"]:
                estado_mouse["disparo_pendiente"] = False

            partida["timer_botiquin"] += 1
            if partida["timer_botiquin"] >= 350:
                partida["timer_botiquin"] = 0
                if len(botiquines) < 2:
                    bx, by = generar_posicion_libre(
                        ANCHO,
                        ALTO,
                        ALTO_HUD,
                        26,
                        26,
                        MUROS,
                        jugador.x,
                        jugador.y,
                        distancia_min_jugador=120,
                    )
                    botiquines.append(Botiquin(bx, by))

            partida["timer_mejora"] += 1
            if partida["timer_mejora"] >= partida["intervalo_mejora"]:
                partida["timer_mejora"] = 0
                partida["intervalo_mejora"] = random.randint(600, 750)
                if len(mejoras_disparo) < 1:
                    mx, my = generar_posicion_libre(
                        ANCHO,
                        ALTO,
                        ALTO_HUD,
                        26,
                        26,
                        MUROS,
                        jugador.x,
                        jugador.y,
                        distancia_min_jugador=120,
                    )
                    mejoras_disparo.append(MejoraDisparo(mx, my))

            for enemigo in enemigos:
                enemigo.actualizar(jugador, MUROS, balas_enemigas)
            separar_enemigos(enemigos, MUROS)


            balas_activas = []
            for bala in balas_jugador:
                bala.mover()
                if not bala.choca_borde_o_muro(MUROS):
                    balas_activas.append(bala)
            balas_jugador = balas_activas
            partida["balas_jugador"] = balas_jugador

            # Mover balas enemigas y verificar muros/bordes
            balas_en_activas = []
            for bala in balas_enemigas:
                bala.mover()
                if not bala.choca_borde_o_muro(MUROS):
                    balas_en_activas.append(bala)
            balas_enemigas = balas_en_activas
            partida["balas_enemigas"] = balas_enemigas

            # Colision: balas del jugador vs enemigos
            balas_restantes = []
            for bala in balas_jugador:
                impacto = False
                for enemigo in enemigos:
                    if hay_colision_circulo(
                        bala.x, bala.y, bala.radio, enemigo.x, enemigo.y, enemigo.radio
                    ):
                        enemigo.vida -= bala.danio
                        impacto = True
                        break
                if not impacto:
                    balas_restantes.append(bala)
            partida["balas_jugador"] = balas_restantes
            balas_jugador = balas_restantes

            # Eliminar enemigos sin vida y sumar puntaje
            enemigos_vivos = []
            for enemigo in enemigos:
                if enemigo.vida <= 0:
                    partida["puntaje"] += enemigo.puntos
                else:
                    enemigos_vivos.append(enemigo)
            partida["enemigos"] = enemigos_vivos
            enemigos = enemigos_vivos

            # Colision: enemigos vs jugador
            for enemigo in enemigos:
                if hay_colision_circulo(
                    jugador.x,
                    jugador.y,
                    jugador.radio,
                    enemigo.x,
                    enemigo.y,
                    enemigo.radio,
                ):
                    jugador.recibir_danio(15)

            # Colision: balas enemigas vs jugador
            balas_en_restantes = []
            for bala in balas_enemigas:
                if hay_colision_circulo(
                    bala.x, bala.y, bala.radio, jugador.x, jugador.y, jugador.radio
                ):
                    jugador.recibir_danio(bala.danio)
                else:
                    balas_en_restantes.append(bala)
            partida["balas_enemigas"] = balas_en_restantes
            balas_enemigas = balas_en_restantes

            # Colision: jugador vs botiquines
            botiquines_restantes = []
            for botiquin in botiquines:
                mitad = botiquin.tam / 2
                if hay_colision(
                    jugador.x - jugador.radio,
                    jugador.y - jugador.radio,
                    jugador.radio * 2,
                    jugador.radio * 2,
                    botiquin.x - mitad,
                    botiquin.y - mitad,
                    botiquin.tam,
                    botiquin.tam,
                ):
                    jugador.vida = min(jugador.vida_max, jugador.vida + botiquin.curacion)
                else:
                    botiquines_restantes.append(botiquin)
            partida["botiquines"] = botiquines_restantes
            botiquines = botiquines_restantes

            mejoras_restantes = []
            for mejora in mejoras_disparo:
                mitad = mejora.tam / 2
                if hay_colision(
                    jugador.x - jugador.radio,
                    jugador.y - jugador.radio,
                    jugador.radio * 2,
                    jugador.radio * 2,
                    mejora.x - mitad,
                    mejora.y - mitad,
                    mejora.tam,
                    mejora.tam,
                ):
                    jugador.tiempo_disparo_rapido = mejora.duracion
                else:
                    mejoras_restantes.append(mejora)
            partida["mejoras_disparo"] = mejoras_restantes
            mejoras_disparo = mejoras_restantes

            # Verificar si se completo la oleada
            if len(enemigos) == 0:
                partida["oleada"] += 1
                partida["enemigos"] = crear_oleada(partida["oleada"], jugador, MUROS)
                enemigos = partida["enemigos"]
                partida["mensaje_oleada"] = 60


            if jugador.vida <= 0:
                estado_juego = "GAME_OVER"
                Partida.objects.create(
                    jugador=nombre_jugador,
                    puntaje=partida["puntaje"],
                    oleada=partida["oleada"],
                )
                top5 = list(Partida.objects.order_by("-puntaje", "-fecha")[:5])


        for botiquin in botiquines:
            botiquin.dibujar(lienzo)
        for mejora in mejoras_disparo:
            mejora.dibujar(lienzo)
        for bala in balas_jugador:
            bala.dibujar(lienzo)
        for bala in balas_enemigas:
            bala.dibujar(lienzo)
        for enemigo in enemigos:
            enemigo.dibujar(lienzo)
        jugador.dibujar(lienzo)


        if estado_juego == "JUGANDO" and partida["mensaje_oleada"] > 0:
            partida["mensaje_oleada"] -= 1
            cv2.putText(
                lienzo,
                f"OLEADA {partida['oleada']}",
                (415, 110),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (50, 90, 200),
                3,
            )


        dibujar_hud(
            lienzo,
            jugador,
            partida["puntaje"],
            partida["oleada"],
            nombre_jugador,
        )


        if estado_juego == "INICIO":
            dibujar_pantalla_inicio(lienzo, nombre_jugador)
        elif estado_juego == "GAME_OVER":
            dibujar_pantalla_game_over(
                lienzo,
                nombre_jugador,
                partida["puntaje"],
                partida["oleada"],
                top5,
            )

        cv2.imshow(NOMBRE_VENTANA, lienzo)


        tecla = cv2.waitKey(20) & 0xFF


        ventana_visible = cv2.getWindowProperty(NOMBRE_VENTANA, cv2.WND_PROP_VISIBLE)
        if tecla == 27 or estado_mouse["click_salir"] or ventana_visible < 1:
            break

        if estado_juego == "INICIO":
            if tecla == 32:  
                estado_juego = "JUGANDO"
                estado_mouse["disparando"] = False
                estado_mouse["disparo_pendiente"] = False

        elif estado_juego == "JUGANDO":
            if tecla in (ord("w"), ord("W")):
                jugador.dx, jugador.dy = 0, -1
            elif tecla in (ord("s"), ord("S")):
                jugador.dx, jugador.dy = 0, 1
            elif tecla in (ord("a"), ord("A")):
                jugador.dx, jugador.dy = -1, 0
            elif tecla in (ord("d"), ord("D")):
                jugador.dx, jugador.dy = 1, 0
            elif tecla == 32:  # Espacio detiene el tanque
                jugador.dx, jugador.dy = 0, 0

        elif estado_juego == "GAME_OVER":
            if tecla in (ord("r"), ord("R")):
                partida = iniciar_nueva_partida()
                estado_juego = "JUGANDO"
                estado_mouse["disparando"] = False
                estado_mouse["disparo_pendiente"] = False

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
