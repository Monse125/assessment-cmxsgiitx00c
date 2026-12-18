# recordatorios

Este servicio arma la lista de recordatorios de pago que les llegan por correo a los apoderados de Colegios Cordillera Azul, una red de cuatro colegios en Santiago (La Florida, Ñuñoa, Maipú y Puente Alto) que cobra sus mensualidades con Toku.

Corre una vez al día con la fecha de envío y devuelve los recordatorios de ese día. Sale **un recordatorio por apoderado y colegio**: dice a quién va (apoderado y correo), desde qué colegio sale (remitente y link de pago) y trae la lista de `cuotas` que se le recuerdan. Cada cuota dice por qué alumno es, su periodo, monto y vencimiento, si está por vencer o vencida, y su motivo de rechazo si el banco rechazó el cargo. Así, un apoderado con dos hijos en el mismo colegio recibe un solo correo, y uno con hijos en dos colegios recibe uno de cada colegio. Los correos los manda otro servicio.

```json
{
  "apoderado": "Rodrigo Soto",
  "email": "rodrigo.soto@example.com",
  "colegio": "Cordillera Azul La Florida",
  "remitente": "Colegio Cordillera Azul La Florida",
  "link_pago": "https://pagos.toku.example/cordillera-azul-la-florida",
  "cuotas": [
    {"cuota_id": 26, "alumno": "Lucas Soto", "periodo": "2026-12", "monto_clp": 185000,
     "vencimiento": "2026-12-03", "motivo_rechazo": null, "tipo": "por_vencer"},
    {"cuota_id": 25, "alumno": "Martina Soto", "periodo": "2026-12", "monto_clp": 185000,
     "vencimiento": "2026-12-03", "motivo_rechazo": null, "tipo": "por_vencer"}
  ]
}
```

## Qué cuotas se recuerdan

Solo las cuotas `pendiente`:

- Las que vencen hoy o en los próximos 3 días: `"tipo": "por_vencer"`.
- Las que llevan entre 1 y 30 días vencidas: `"tipo": "vencida"`.

Las cuotas `en_proceso` (cargo automático que el banco todavía no resuelve), `pagada` y `anulada` no se recuerdan. Si el banco rechaza el cargo, la cuota vuelve a `pendiente` y el recordatorio trae su `motivo_rechazo` (`null` si nunca fue rechazada), para que el correo lo mencione.

Cada colegio de la red es una cuenta distinta en Toku, con su propio remitente y su propio link de pago.

## Cómo levantarlo

Necesitas Python 3.11 o superior.

1. Haz fork de este repositorio en GitHub y clona tu fork.
2. En la carpeta del repositorio, crea un entorno virtual, instala las dependencias y corre los tests:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   pytest
   ```

   En Windows, crea el entorno con `py -m venv .venv` y actívalo con `.venv\Scripts\activate`.

3. Levanta la API:

   ```bash
   uvicorn app.main:app --reload
   ```

   Y en otra terminal:

   ```bash
   curl "http://127.0.0.1:8000/recordatorios?fecha=2026-12-01"
   ```

   Sin `fecha`, usa la de hoy. La documentación interactiva queda en <http://127.0.0.1:8000/docs>.

En cada llamada, la API carga los datos de demo (`app/datos_demo.py`) en una base SQLite en memoria, así que no hay nada que configurar. Los datos tienen cuotas de octubre a diciembre de 2026.

En producción el servicio corre sobre PostgreSQL; acá usamos SQLite para que lo levantes en un minuto. El SQL tiene que funcionar en ambos.

## Módulos

| Archivo | Qué hace |
|---|---|
| `app/main.py` | La API: `GET /recordatorios?fecha=AAAA-MM-DD`. |
| `app/recordatorios.py` | Arma los recordatorios de una fecha. |
| `app/schema.sql` | Las tablas: colegios, apoderados, alumnos, cuotas y alertas para Operaciones. |
| `app/db.py` | Abre la conexión, crea las tablas y carga los datos de demo. |
| `app/datos_demo.py` | Los colegios, apoderados, alumnos y cuotas de demo. |
| `app/calendario.py` | Días hábiles en Chile, con los feriados de 2026. |
| `app/alertas.py` | Deja una alerta para que Operaciones revise una cuota a mano. |
| `app/rebotes.py` | Procesa los correos que rebotan. |
| `tests/` | Los tests, con pytest. |
