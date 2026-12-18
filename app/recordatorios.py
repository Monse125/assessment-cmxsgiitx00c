"""Recordatorios de pago que reciben los apoderados por correo."""

import sqlite3
from datetime import date, timedelta

AVISO_PREVIO = timedelta(days=3)
ATRASO_MAXIMO = timedelta(days=30)

CONSULTA = """
    SELECT ap.id AS apoderado_id,
           ap.nombre AS apoderado,
           ap.email,
           co.id AS colegio_id,
           co.nombre AS colegio,
           co.remitente,
           co.link_pago,
           c.id AS cuota_id,
           al.nombre AS alumno,
           c.periodo,
           c.monto_clp,
           c.vencimiento,
           c.motivo_rechazo
      FROM cuotas c
      JOIN alumnos al ON al.id = c.alumno_id
      JOIN apoderados ap ON ap.id = al.apoderado_id
      JOIN colegios co ON co.id = al.colegio_id
     WHERE c.estado = 'pendiente'
       AND c.vencimiento BETWEEN ? AND ?
     ORDER BY ap.nombre, co.nombre, c.vencimiento, al.nombre
"""

CAMPOS_CUOTA = ("cuota_id", "alumno", "periodo", "monto_clp", "vencimiento", "motivo_rechazo")


def recordatorios_para(conn: sqlite3.Connection, fecha: date) -> list[dict]:
    """Recordatorios que salen en `fecha`: cuotas pendientes que vencen en los
    próximos tres días o que llevan entre 1 y 30 días vencidas.

    Solo se recuerdan las cuotas `pendiente`. Las `en_proceso` tienen un cargo
    automático que el banco aún no resuelve; si lo rechaza, la cuota vuelve a
    `pendiente` con su `motivo_rechazo`, que va en el recordatorio. Las
    `pagada` y `anulada` no se cobran.

    Sale un recordatorio por apoderado y colegio, con todas sus cuotas: un
    apoderado con varios hijos en el mismo colegio recibe un solo correo, y uno
    con hijos en colegios distintos recibe uno por colegio, cada uno con su
    remitente y su link de pago."""
    filas = conn.execute(CONSULTA, (fecha - ATRASO_MAXIMO, fecha + AVISO_PREVIO))
    recordatorios: dict[tuple[int, int], dict] = {}
    for fila in filas:
        recordatorio = recordatorios.setdefault(
            (fila["apoderado_id"], fila["colegio_id"]),
            {
                "apoderado": fila["apoderado"],
                "email": fila["email"],
                "colegio": fila["colegio"],
                "remitente": fila["remitente"],
                "link_pago": fila["link_pago"],
                "cuotas": [],
            },
        )
        recordatorio["cuotas"].append({
            **{campo: fila[campo] for campo in CAMPOS_CUOTA},
            "tipo": "por_vencer" if fila["vencimiento"] >= fecha else "vencida",
        })
    return list(recordatorios.values())
