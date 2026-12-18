from datetime import date

from app.recordatorios import recordatorios_para

FECHA = date(2026, 12, 1)


def de(apoderado, recordatorios):
    return [r for r in recordatorios if r["apoderado"] == apoderado]


def test_cuota_vencida_recibe_recordatorio(conn):
    recordatorios = de("Felipe Araya", recordatorios_para(conn, FECHA))

    assert len(recordatorios) == 1
    assert recordatorios[0]["cuotas"][0]["tipo"] == "vencida"
    assert recordatorios[0]["link_pago"] == "https://pagos.toku.example/cordillera-azul-puente-alto"


def test_cuota_pagada_no_recibe_recordatorio(conn):
    assert de("Sofía Herrera", recordatorios_para(conn, FECHA)) == []


# --- Cuotas en proceso (CEP) ---

LUNES = date(2026, 11, 30)


def resolver_cargo(conn, cuota_id, estado, motivo_rechazo=None):
    """Simula la respuesta del banco a un cargo automático en proceso."""
    with conn:
        conn.execute(
            "UPDATE cuotas SET estado = ?, en_proceso_desde = NULL, motivo_rechazo = ?"
            " WHERE id = ?",
            (estado, motivo_rechazo, cuota_id),
        )


def test_cuota_en_proceso_no_recibe_recordatorio(conn):
    # Cuota 29: cargo automático lanzado el viernes 27-11, el banco aún no responde.
    assert de("Paula Muñoz", recordatorios_para(conn, LUNES)) == []


def test_cuota_en_proceso_vencida_no_recibe_recordatorio(conn):
    # Cuota 21: en proceso desde el 17-11, venció el 20-11.
    assert de("Marcela Díaz", recordatorios_para(conn, FECHA)) == []


def test_cuota_anulada_no_recibe_recordatorio(conn):
    assert de("Andrea Lagos", recordatorios_para(conn, FECHA)) == []


def test_cargo_aprobado_no_recibe_recordatorio(conn):
    resolver_cargo(conn, 29, "pagada")

    assert de("Paula Muñoz", recordatorios_para(conn, LUNES)) == []


def test_cargo_rechazado_vuelve_a_recordarse_con_su_motivo(conn):
    resolver_cargo(conn, 29, "pendiente", "fondos insuficientes")

    recordatorios = de("Paula Muñoz", recordatorios_para(conn, LUNES))

    assert len(recordatorios) == 1
    [cuota] = recordatorios[0]["cuotas"]
    assert cuota["cuota_id"] == 29
    assert cuota["tipo"] == "por_vencer"
    assert cuota["motivo_rechazo"] == "fondos insuficientes"


def test_cuota_rechazada_informa_motivo(conn):
    # Cuota 18: rechazada por fondos insuficientes, vencida el 24-11.
    recordatorios = de("Luis Vidal", recordatorios_para(conn, FECHA))

    assert len(recordatorios) == 1
    [cuota] = recordatorios[0]["cuotas"]
    assert cuota["tipo"] == "vencida"
    assert cuota["motivo_rechazo"] == "fondos insuficientes"


def test_cuota_sin_rechazo_no_trae_motivo(conn):
    recordatorios = de("Felipe Araya", recordatorios_para(conn, FECHA))

    assert recordatorios[0]["cuotas"][0]["motivo_rechazo"] is None
