# Feature: Cuotas en proceso (CEP)

Rama: `feature/cuotas-en-proceso`

## Problema reportado

> "Me descontaron la mensualidad el viernes y hoy me llegó un recordatorio."
> — apoderada de Colegios Cordillera Azul (La Florida)

## Contexto de negocio

Una cuota con cargo automático pasa por estos estados:

```
pendiente ──(se lanza el cargo)──▶ en_proceso ──(banco aprueba)──▶ pagada
                                       │
                                       └──(banco rechaza)──▶ pendiente + motivo_rechazo
```

- `en_proceso`: el banco tiene el cargo y lo resuelve en algunos días. `en_proceso_desde` guarda desde cuándo está así.
- Si el banco rechaza el cargo, la cuota vuelve a `pendiente` y queda registrado el `motivo_rechazo` (por ejemplo, "fondos insuficientes").

## Diagnóstico

### Cómo se arman hoy los recordatorios

- `GET /recordatorios?fecha=X` (`app/main.py`) llama a `recordatorios_para()` (`app/recordatorios.py`).
- Una sola consulta SQL busca cuotas con `estado != 'pagada'` y vencimiento entre X-30 y X+3 días.
- Cada cuota genera un recordatorio (un dict con atributos), marcado como `por_vencer` o `vencida`.
- **Este servicio no arma el texto del correo.** Solo entrega los atributos; otro servicio redacta y envía el correo (README).

### Causa

El filtro `estado != 'pagada'` deja pasar las cuotas `en_proceso`, y también las `anulada`.

Caso reproducido con los datos de demo: cuota 29 (Isidora Muñoz, La Florida, $185.000, vence 03-12), `en_proceso` desde el viernes 27-11-2026. El lunes 30-11 ya sale como `por_vencer`, y lo haría todos los días hasta su vencimiento y después como `vencida`.

Otros casos encontrados en los datos de demo:

| Cuota | Situación | Recordatorio hoy |
|---|---|---|
| 21 | `en_proceso` desde 17-11, venció 20-11 (lleva más de 10 días hábiles en proceso) | sale como `vencida` |
| 35 | `en_proceso` desde 30-11 | sale como `por_vencer` |
| 36 | `anulada` | sale como `por_vencer` |
| 18 | `pendiente` con `motivo_rechazo = "fondos insuficientes"` | sale como `vencida`, sin mencionar el rechazo |

## Plan

_Estado: aprobado e implementado._

1. **No enviar recordatorios de cuotas `en_proceso`** (ni de cuotas `anulada`).
   En `app/recordatorios.py`, el filtro pasa de `c.estado != 'pagada'` a `c.estado = 'pendiente'`. Es SQL estándar, así que funciona en SQLite y PostgreSQL.
2. **Exponer el motivo de rechazo.** Se agrega `c.motivo_rechazo` al SELECT, de modo que cada recordatorio incluya `motivo_rechazo` (`null` si no hay). Así el servicio de correos puede mencionar el rechazo en el texto. `tipo` se mantiene igual (`por_vencer` / `vencida`) para no romper al consumidor.
3. **Tests** en `tests/test_recordatorios.py`.

## Preguntas abiertas para el jefe (fuera de alcance)

- **Cuotas pegadas en proceso.** Con CEP, una cuota `en_proceso` deja de recibir recordatorios. Si el banco nunca la resuelve, nadie se entera. Caso en demo: la cuota 21 (Marcela Díaz) está en proceso desde el 17-11.
  - ¿Se quiere avisar a Operaciones (`avisar_operaciones()`) pasado cierto plazo?
  - ¿Cuántos días hábiles se considera "pegada"?
  - ¿Quién genera la alerta? No debería ser el GET de recordatorios, porque crearía una alerta repetida cada día.

## Bitácora

- Se creó la rama `feature/cuotas-en-proceso` y este documento con el diagnóstico.
- El arreglo de alerta por cuotas pegadas en proceso quedó fuera de alcance (ver "Preguntas abiertas").
- **Implementado** en `app/recordatorios.py`:
  - `WHERE c.estado != 'pagada'` → `WHERE c.estado = 'pendiente'`.
  - `c.motivo_rechazo` se agrega al SELECT; cada recordatorio trae `motivo_rechazo` (`null` si no hay).
  - `tipo` no cambia (`por_vencer` / `vencida`).
- **Tests** agregados en `tests/test_recordatorios.py`:
  - `test_cuota_en_proceso_no_recibe_recordatorio`: cuota 29 el 30-11 (caso reportado).
  - `test_cuota_en_proceso_vencida_no_recibe_recordatorio`: cuota 21.
  - `test_cuota_anulada_no_recibe_recordatorio`: cuota 36.
  - `test_cargo_aprobado_no_recibe_recordatorio`: el banco aprueba la cuota 29.
  - `test_cargo_rechazado_vuelve_a_recordarse_con_su_motivo`: el banco rechaza la cuota 29.
  - `test_cuota_rechazada_informa_motivo`: cuota 18, "fondos insuficientes".
  - `test_cuota_sin_rechazo_no_trae_motivo`.
  - Con el código original fallan 6 de los 7; con el arreglo pasan todos.
- README actualizado con la regla de estados y el campo `motivo_rechazo`.
- **Para el servicio de correos:** el campo nuevo `motivo_rechazo` es aditivo (no rompe nada); hay que usarlo en el texto del correo cuando no es `null`.
