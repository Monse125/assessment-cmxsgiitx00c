"""Recordatorios agrupados por apoderado y colegio.

Caso reportado ("me llegaron tres correos iguales"): Rodrigo Soto tiene tres
alumnos, Martina y Lucas en La Florida y Emilia en Ñuñoa. Sus tres cuotas de
diciembre vencen el 03-12 y están pendientes. El lunes 30-11 es el primer día
en que entran a la ventana de aviso.
"""

from collections import Counter
from datetime import date

from app.recordatorios import ATRASO_MAXIMO, AVISO_PREVIO, recordatorios_para

LUNES = date(2026, 11, 30)
FECHA = date(2026, 12, 1)

LINK_LA_FLORIDA = "https://pagos.toku.example/cordillera-azul-la-florida"
LINK_NUNOA = "https://pagos.toku.example/cordillera-azul-nunoa"


def de(apoderado, recordatorios):
    return [r for r in recordatorios if r["apoderado"] == apoderado]


def por_colegio(recordatorios):
    return {r["colegio"]: r for r in recordatorios}


def test_rodrigo_recibe_un_recordatorio_por_colegio(conn):
    recordatorios = por_colegio(de("Rodrigo Soto", recordatorios_para(conn, LUNES)))

    assert set(recordatorios) == {"Cordillera Azul La Florida", "Cordillera Azul Ñuñoa"}

    la_florida = recordatorios["Cordillera Azul La Florida"]
    assert la_florida["remitente"] == "Colegio Cordillera Azul La Florida"
    assert la_florida["link_pago"] == LINK_LA_FLORIDA
    assert [(c["cuota_id"], c["alumno"]) for c in la_florida["cuotas"]] == [
        (26, "Lucas Soto"),
        (25, "Martina Soto"),
    ]

    nunoa = recordatorios["Cordillera Azul Ñuñoa"]
    assert nunoa["remitente"] == "Colegio Cordillera Azul Ñuñoa"
    assert nunoa["link_pago"] == LINK_NUNOA
    assert [(c["cuota_id"], c["alumno"]) for c in nunoa["cuotas"]] == [(27, "Emilia Soto")]


def test_hermanos_en_el_mismo_colegio_reciben_un_solo_recordatorio(conn):
    # Joaquín y Antonia Pino, ambos en Maipú, cuotas 31 y 32.
    recordatorios = de("Jorge Pino", recordatorios_para(conn, FECHA))

    assert len(recordatorios) == 1
    assert {c["cuota_id"] for c in recordatorios[0]["cuotas"]} == {31, 32}


def test_apoderado_con_una_cuota_recibe_un_recordatorio_con_una_cuota(conn):
    recordatorios = de("Felipe Araya", recordatorios_para(conn, FECHA))

    assert len(recordatorios) == 1
    assert [c["cuota_id"] for c in recordatorios[0]["cuotas"]] == [22]


def test_cada_cuota_conserva_su_tipo_y_motivo_dentro_del_grupo(conn):
    # Martina tiene además la cuota de noviembre pendiente, rechazada por el banco.
    with conn:
        conn.execute(
            "UPDATE cuotas SET estado = 'pendiente', motivo_rechazo = 'cuenta cerrada'"
            " WHERE id = 13"
        )

    la_florida = por_colegio(de("Rodrigo Soto", recordatorios_para(conn, FECHA)))[
        "Cordillera Azul La Florida"
    ]
    cuotas = {c["cuota_id"]: c for c in la_florida["cuotas"]}

    assert set(cuotas) == {13, 25, 26}
    assert (cuotas[13]["tipo"], cuotas[13]["motivo_rechazo"]) == ("vencida", "cuenta cerrada")
    assert (cuotas[25]["tipo"], cuotas[25]["motivo_rechazo"]) == ("por_vencer", None)


def test_agrupar_no_pierde_ni_duplica_cuotas(conn):
    esperadas = {
        fila[0]
        for fila in conn.execute(
            "SELECT id FROM cuotas WHERE estado = 'pendiente' AND vencimiento BETWEEN ? AND ?",
            (FECHA - ATRASO_MAXIMO, FECHA + AVISO_PREVIO),
        )
    }
    ids = [c["cuota_id"] for r in recordatorios_para(conn, FECHA) for c in r["cuotas"]]

    assert [i for i, n in Counter(ids).items() if n > 1] == []
    assert set(ids) == esperadas


def test_un_recordatorio_por_apoderado_y_colegio(conn):
    claves = [(r["email"], r["colegio"]) for r in recordatorios_para(conn, FECHA)]

    assert len(claves) == len(set(claves))
