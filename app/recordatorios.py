"""Recordatorios de pago que reciben los apoderados por correo."""

import sqlite3
from datetime import date, timedelta

AVISO_PREVIO = timedelta(days=3)
ATRASO_MAXIMO = timedelta(days=30)

CONSULTA = """
    SELECT c.id AS cuota_id,
           ap.nombre AS apoderado,
           ap.email,
           al.nombre AS alumno,
           co.nombre AS colegio,
           co.remitente,
           co.link_pago,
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
     ORDER BY ap.nombre, c.vencimiento, al.nombre
"""


def recordatorios_para(conn: sqlite3.Connection, fecha: date) -> list[dict]:
    """Recordatorios que salen en `fecha`: cuotas pendientes que vencen en los
    próximos tres días o que llevan entre 1 y 30 días vencidas.

    Solo se recuerdan las cuotas `pendiente`. Las `en_proceso` tienen un cargo
    automático que el banco aún no resuelve; si lo rechaza, la cuota vuelve a
    `pendiente` con su `motivo_rechazo`, que va en el recordatorio. Las
    `pagada` y `anulada` no se cobran."""
    filas = conn.execute(CONSULTA, (fecha - ATRASO_MAXIMO, fecha + AVISO_PREVIO))
    return [
        {**dict(fila), "tipo": "por_vencer" if fila["vencimiento"] >= fecha else "vencida"}
        for fila in filas
    ]
