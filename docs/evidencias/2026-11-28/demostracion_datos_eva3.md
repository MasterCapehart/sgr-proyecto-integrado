# Preparación y verificación de la demostración DEMO-EVA3

Fecha: 29 de noviembre de 2026.

## Contexto y alcance

La delegación se selecciona por código D01 y el período por fechas 2026-10-01 a 2026-12-31. Los identificadores internos dependen de cada base: no deben copiarse de local a AWS. Los roles existentes se reutilizan sin modificar sus permisos. Las cuentas originales del sistema se conservan.

La carga prepara cuatro funcionarios evaluables y un control sin evaluación. Crea las cuentas QA que falten. Las cuentas existentes conservan clave, rol y estado; si pertenecen a otro contexto, la operación se detiene. Las credenciales no forman parte de este documento ni del código fuente.

## Carga segura

Desde el backend, con el entorno correcto y una copia de seguridad previa:

```sh
# Solo se necesita una contraseña para crear cuentas nuevas.
# Introducir SGR_DEMO_PASSWORD mediante el gestor privado de variables del entorno.
python manage.py cargar_datos_demo_eva3 --delegacion D01
python manage.py verificar_demo_eva3 --delegacion D01
```

El comando valida roles, delegación, fechas y período abierto antes de cargar. Una transacción revierte toda la carga si se produce un error. Reejecutarlo no elimina registros, no cambia identificadores existentes, no reinicia contraseñas ni reemplaza decisiones o respaldos. No equivale a reiniciar o borrar una demostración. Si un registro ya fue modificado, se conserva; el verificador informa las discrepancias respecto al escenario inicial.

## Cálculos preparados

| Cuenta | Meta | Registradas / válidas | Resultado esperado del ítem |
|---|---:|---:|---|
| demo_eva3_a | 10 | 13 / 13 | Aporte 12; exceso 1; cumplimiento 120 % |
| demo_eva3_b | 10 | 8 / 6 | Una pendiente y una rechazada; cumplimiento 60 % |
| demo_eva3_c | 10 | 2 / 2 | Cumplimiento 20 % |
| demo_eva3_d | 10 original | 8 / 8 | Ausencia 15 días; 51/66 disponibles; meta mostrada 7,73; cumplimiento 103,53 % |
| demo_eva3_sin_eval | Sin asignación individual ni calendario | 0 | Sin evaluación |

En D la fórmula usa precisión completa: 10 × 51 / 66 = 7,727272…; 8 / (10 × 51 / 66) × 100 = 103,529411… %. No se divide por la meta ya redondeada. El índice de los cuatro casos es 74,22 % según el motor colectivo. Otros integrantes o ítems existentes pueden modificar el índice del tablero completo.

Los colores dependen del objetivo laboral al día. El umbral relativo se consulta en la regla vigente; esta carga no cambia las reglas del semáforo. Los 66 días corresponden a un calendario ficticio lunes a viernes sin excepciones; no representan un calendario oficial de feriados.

Las actividades numéricas son datos iniciales de cálculo y su ítem no exige archivo. No se presentan como prueba de un proceso de aprobación ejecutado por un usuario. Sus sectores se distribuyen entre Las Compañías, Avenida del Mar, Ceres y La Antena: referencias territoriales ficticias de demostración, no nuevas delegaciones oficiales.

## Flujo de respaldos separado

El ítem DEMO-EVA3-FLUJO exige evidencia. Se preparan tres actividades de funcionario1.qa, sin meta asignada para no modificar A–D:

- DEMO-EVA3-FLUJO-APROBAR: adjuntar PDF ficticio; un verificador distinto del autor aprueba el respaldo y decide sobre la actividad.
- DEMO-EVA3-FLUJO-PENDIENTE: adjuntar PDF y conservar pendiente.
- DEMO-EVA3-FLUJO-CORREGIR: devolver el respaldo, adjuntar una versión que lo reemplace y revisar nuevamente. Conservar ambas versiones y las decisiones.

Usar las rutas normales de carga, revisión y descarga. La simple inserción de datos no acredita este flujo. Registrar por separado si la comprobación se hizo mediante cliente HTTP, pruebas automatizadas o navegador.

## Registros de apoyo

- Seis compromisos: dos abiertos con fechas 26 y 28/11, uno abierto al 02/12, uno abierto al 15/12 y dos finalizados. Los conteos vencidos/próximos se calculan con la fecha real; no permanecen siempre en 2 y 1.
- Dos expedientes sociales: abierto con seguimiento y cierre administrativo sin beneficio, sin inventar entrega de informe.
- Tres cartas: ingresada, derivada y finalizada.
- Un reclamo y una felicitación, sin atribuirles funciones de respuesta o puntaje no implementadas.
- Dos organizaciones ficticias y tres hitos (15/10/2026, 05/12/2026 y 20/01/2027).

## Evidencia de cierre

Conservar la salida completa de la suite y del verificador. Contrastar tarjeta → listado → Excel con los mismos filtros. Probar acceso con los seis roles, descarga autorizada y aislamiento entre delegaciones. Las pruebas aisladas de media jornada y solapamientos revierten sus datos al terminar; no alteran el escenario D de 15 días.

La versión de código se obtiene de /api/version/. La documentación y los resultados de una base local no acreditan por sí solos el despliegue o la carga en AWS. Las capturas e informe anteriores a esta carga deben actualizarse después de comprobar el entorno final.
