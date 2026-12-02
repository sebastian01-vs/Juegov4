import math
import random


def hay_colision(xA, yA, anchoA, altoA, xB, yB, anchoB, altoB):
    return (
        xA < xB + anchoB
        and xA + anchoA > xB
        and yA < yB + altoB
        and yA + altoA > yB
    )


def hay_colision_circulo(x1, y1, r1, x2, y2, r2):
    dx = x2 - x1
    dy = y2 - y1
    distancia = math.sqrt(dx * dx + dy * dy)
    return distancia < (r1 + r2)


def generar_posicion_libre(
    ancho_mapa,
    alto_mapa,
    alto_hud,
    ancho_obj,
    alto_obj,
    muros,
    jugador_x,
    jugador_y,
    distancia_min_jugador=160,
    margen=30,
):
    min_x = margen + ancho_obj // 2
    max_x = ancho_mapa - margen - ancho_obj // 2
    min_y = alto_hud + margen + alto_obj // 2
    max_y = alto_mapa - margen - alto_obj // 2


    for _ in range(200):
        cx = random.randint(min_x, max_x)
        cy = random.randint(min_y, max_y)


        dist_jugador = math.sqrt((cx - jugador_x) ** 2 + (cy - jugador_y) ** 2)
        if dist_jugador < distancia_min_jugador:
            continue


        choca_muro = False
        for mx, my, mw, mh in muros:
            if hay_colision(
                cx - ancho_obj / 2 - 10,
                cy - alto_obj / 2 - 10,
                ancho_obj + 20,
                alto_obj + 20,
                mx,
                my,
                mw,
                mh,
            ):
                choca_muro = True
                break

        if not choca_muro:
            return float(cx), float(cy)


    for _ in range(100):
        cx = random.randint(min_x, max_x)
        cy = random.randint(min_y, max_y)
        choca_muro = False
        for mx, my, mw, mh in muros:
            if hay_colision(
                cx - ancho_obj / 2,
                cy - alto_obj / 2,
                ancho_obj,
                alto_obj,
                mx,
                my,
                mw,
                mh,
            ):
                choca_muro = True
                break
        if not choca_muro:
            return float(cx), float(cy)

    return float(min_x), float(min_y)
