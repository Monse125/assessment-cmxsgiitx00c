# Feature: Recordatorios agrupados

Rama: `feature/recordatorios-agrupados`

## Problema reportado

> "Me llegaron tres correos iguales."
> — apoderado de Colegios Cordillera Azul con tres hijos en dos colegios

## Datos del caso (demo)

- Rodrigo Soto (apoderado 1) tiene tres alumnos: Martina y Lucas en La Florida (`tk-cl-10431`), y Emilia en Ñuñoa (`tk-cl-10432`).
- Sus cuotas de diciembre: 25 y 26 (La Florida, $185.000 cada una) y 27 (Ñuñoa, $210.000). Las tres vencen el 03-12 y están `pendiente`.

## Diagnóstico con tests

Primera versión de `tests/test_recordatorios_agrupados.py`, corrida contra el código sin modificar (antes de implementar).

| Test | Qué verifica | Resultado |
|---|---|---|
| `test_no_hay_cuotas_duplicadas_en_un_mismo_dia` | El JOIN no duplica filas | PASA |
| `test_cada_cuota_sale_con_el_link_de_su_colegio` | El remitente y el link de cada cuota son los de su colegio | PASA |
| `test_h1_un_recordatorio_por_colegio_en_el_dia` | El 30-11 salen 2 recordatorios (uno por colegio) | FALLA: salen 3 |
| `test_h2_la_misma_cuota_no_se_repite_al_dia_siguiente` | Las cuotas del 30-11 no se repiten el 01-12 | FALLA: se repiten las 25, 26 y 27 |

### Conclusiones

- **Se descartan** dos causas: no hay filas duplicadas por error de SQL y no hay links cruzados entre colegios.
- **H1 confirmada:** se genera un recordatorio por cuota, sin agrupar. Rodrigo recibe 3 correos el mismo día y dos de ellos (La Florida) solo se diferencian en el nombre del alumno.
- **H2 (repetición diaria):** la misma cuota se vuelve a recordar cada día mientras esté en la ventana. **Decisión: es el comportamiento esperado y no se cambia.** Se eliminó su test.
- **El problema a resolver es H1.**

## Decisiones

- Hay libertad para definir cómo agrupar. Opciones evaluadas:
  - **Por apoderado** (1 correo para Rodrigo): mezcla en un solo correo dos cuentas Toku distintas, con dos remitentes y dos links de pago. Habría que elegir un remitente que no corresponde a una de las cuotas.
  - **Por apoderado + colegio** (2 correos para Rodrigo): cada correo sale de su colegio, con su remitente y su link, y agrupa a los hermanos del mismo colegio. Elimina los correos idénticos, que eran los de La Florida.
- **Decisión: apoderado + colegio** (aprobado).

## Implementación

En `app/recordatorios.py`:
- La consulta trae además `apoderado_id` y `colegio_id`, y ordena por apoderado, colegio, vencimiento y alumno. El SQL sigue siendo estándar (SQLite y PostgreSQL); la agrupación se hace en Python.
- `recordatorios_para()` agrupa las filas por `(apoderado_id, colegio_id)`. Cada recordatorio trae los datos del apoderado y del colegio, y una lista `cuotas`.
- Cada cuota conserva su propio `tipo` (`por_vencer` / `vencida`) y su `motivo_rechazo` (de la feature CEP), porque en un mismo grupo puede haber cuotas de distinto tipo.
- Esta rama parte de `feature/cuotas-en-proceso`, porque ambas tocan la misma consulta.

### Nueva forma de la respuesta (cambio que rompe al consumidor)

```json
{
  "apoderado": "...", "email": "...",
  "colegio": "...", "remitente": "...", "link_pago": "...",
  "cuotas": [
    {"cuota_id": 0, "alumno": "...", "periodo": "AAAA-MM", "monto_clp": 0,
     "vencimiento": "AAAA-MM-DD", "motivo_rechazo": null, "tipo": "por_vencer"}
  ]
}
```

Antes cada recordatorio era una cuota plana. **El servicio de correos debe adaptarse** para recorrer `cuotas` (y mostrar `motivo_rechazo` cuando no es `null`). Hay que coordinar el despliegue de ambos.

### Tests (`tests/test_recordatorios_agrupados.py`)

- `test_rodrigo_recibe_un_recordatorio_por_colegio`: caso reportado, 30-11. La Florida trae las cuotas 25 y 26, Ñuñoa la 27, cada uno con su remitente y link.
- `test_hermanos_en_el_mismo_colegio_reciben_un_solo_recordatorio`: Jorge Pino (Maipú).
- `test_apoderado_con_una_cuota_recibe_un_recordatorio_con_una_cuota`: Felipe Araya.
- `test_cada_cuota_conserva_su_tipo_y_motivo_dentro_del_grupo`: una cuota vencida y rechazada junto a cuotas por vencer.
- `test_agrupar_no_pierde_ni_duplica_cuotas`: todas las cuotas de la ventana aparecen exactamente una vez.
- `test_un_recordatorio_por_apoderado_y_colegio`.
- Con el código anterior fallan los 6; con el cambio pasan. Los tests existentes se adaptaron a la nueva forma.
- Verificado también contra la API levantada: el 30-11 salen 5 recordatorios en total (antes 11), y Rodrigo recibe 2.

## Bitácora

- Se creó la rama `feature/recordatorios-agrupados` desde `main`.
- Se agregaron los tests de diagnóstico: 2 pasan y 2 fallan, como se esperaba.
- H2 (repetición diaria) se declaró comportamiento esperado; se eliminó su test.
- Se decidió agrupar por apoderado + colegio.
- La rama se rehízo sobre `feature/cuotas-en-proceso` (no tenía commits propios).
- Implementado, con tests nuevos y README actualizado con la nueva forma de la respuesta.
