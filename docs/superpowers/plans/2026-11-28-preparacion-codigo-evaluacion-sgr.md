# Preparación del código SGR antes de la evaluación — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Esta guía no autoriza despliegues ni cambios de datos productivos por sí misma; respetar el alcance solicitado en la sesión de implementación.

**Goal:** Preparar una versión estable, reproducible y demostrable del SGR que cumpla los requisitos y pueda documentarse sin afirmar capacidades no probadas.

**Architecture:** Conservar la arquitectura existente Django/MySQL y frontend modular. Aplicar validaciones y permisos en servidor; las interfaces deben consumir las mismas reglas y filtros. Las correcciones se prueban en un entorno aislado antes de publicar una versión identificable.

**Tech Stack:** Django, MySQL, JavaScript, Nginx/Gunicorn, AWS y almacenamiento privado configurado.

**Spec:** Instrucciones_Evaluacion_3_SGR.pdf, Requerimientos_Complementarios_SGR.pdf, descriptor de funciones y acuerdos de alcance aceptados. Rutas de las instrucciones: /Users/danielflores/Downloads/Instrucciones_Evaluacion_3_SGR.pdf y /Users/danielflores/Desktop/Proyecto Integrado/Requerimientos_Complementarios_SGR.pdf.

## Cómo utilizar esta guía

Base revisada: commit 85858f4, 28/11/2026. No todo lo enumerado está pendiente de implementar: se distinguen correcciones confirmadas, verificaciones de funciones existentes y evidencias de aceptación. No rehacer funciones que ya cumplen ni ampliar el proyecto con subsistemas no solicitados.

Prioridades: P1 = defecto o requisito incompleto; P2 = precisión/mantenimiento; V = verificación antes de entrega; E = evidencia operativa. Antes de cada corrección: reproducir el problema, añadir prueba significativa, confirmar el fallo, corregir, repetir esa prueba y las regresiones afectadas. No cambiar pruebas para ocultar fallos.

## 1. Preparar la versión de trabajo — V

Archivos: README.md, backend/README.md, backend/requirements.txt, backend/requirements-production.txt.

- [ ] Registrar commit de partida y cambios locales; preservar trabajo existente.
- [ ] Separar entorno de desarrollo/pruebas y producción; usar datos ficticios en las pruebas.
- [ ] Disponer de un respaldo y forma comprobada de recuperación antes de migrar datos existentes.
- [ ] Instalar dependencias según versiones compatibles documentadas.
- [ ] Mantener configuración privada fuera del repositorio; conservar .env existente, no sobrescribirlo con la plantilla.
- [ ] Limitar los cambios al alcance de entrega: correcciones necesarias y requisitos pendientes.

Resultado: se puede identificar qué código se prueba y ejecutarlo sin depender de archivos privados de otro equipo.

## 2. Base de datos, migraciones y datos de prueba — V

Archivos: backend/core/models.py, modelos especializados, backend/core/migrations/.

- [ ] Ejecutar check, revisar migraciones aplicadas y plan de migración.
- [ ] Comprobar con makemigrations --check --dry-run que no hay cambios de modelos sin migración.
- [ ] Ensayar migraciones en una base vacía y en una copia representativa de la anterior.
- [ ] Verificar claves, relaciones, restricciones y unicidad de códigos, usuarios, correos y RUN normalizados según entidad.
- [ ] Revisar índices sobre filtros realmente usados y consultas lentas medidas; no añadir índices indiscriminadamente.
- [ ] Mantener datos de prueba reproducibles: delegaciones, roles, cargos, territorios, personas ficticias, períodos, catálogos, planes y casos de cada flujo.
- [ ] Garantizar que los ejemplos de SQL/modelo de datos entregados coincidan con las migraciones vigentes. Identificar a qué entorno pertenece el conteo de tablas.
- [ ] No borrar migraciones ni utilizar --fake como solución general a diferencias de esquema.

Resultado: instalación limpia y actualización conservan integridad; pruebas no escriben en producción.

## 3. Acceso, activación y recuperación — V

Archivos: backend/core/local_api.py, backend/core/views.py, frontend/assets/js/modules/login.js, recuperacion.js y usuarios.js.

- [ ] Ingreso correcto/incorrecto, cuenta inactiva, rol deshabilitado y sesión vencida muestran respuestas coherentes.
- [ ] Alta utiliza el flujo de activación vigente: administrador no fija la contraseña final del funcionario.
- [ ] Activación y recuperación usan caducidad diferenciada documentada; códigos de uso único y reemplazo de códigos anteriores tras entrega válida.
- [ ] Recuperación acepta correo y nombre de usuario y envía exclusivamente al correo registrado.
- [ ] Cuenta inexistente no permite deducir su existencia por el contenido de la respuesta.
- [ ] Comprobar límites de intentos, reenvío, bloqueo y liberación según política implementada.
- [ ] Códigos caducados o consumidos no permiten cambiar contraseña; confirmaciones distintas se rechazan.
- [ ] Verificar envío real en entorno autorizado, sin incluir contraseñas ni códigos en informes/logs públicos.

Resultado: recorrido completo alta→activación→ingreso y recuperación→verificación→cambio→nuevo ingreso demostrado; no basta HTTP200.

## 4. Roles y aislamiento por delegación — V

Archivos: backend/core/domain_permissions.py, domain_api.py, local_api.py y endpoints de cada módulo.

- [ ] Matriz de Administrador, Delegado, Coordinador, Funcionario, Verificador y Consulta coincide con acuerdos.
- [ ] Permisos de ver, crear, editar, revisar, exportar, reasignar, cerrar y reabrir se comprueban en servidor.
- [ ] Cambiar identificadores o delegación en una solicitud no expone datos ajenos.
- [ ] Archivos privados y exportaciones aplican el mismo alcance que los listados.
- [ ] Cambiar delegación activa refresca contexto y resultados sin conservar datos visibles del contexto anterior.
- [ ] No confundir los seis roles de acceso con los siete cargos del descriptor ni dar superusuario a todos para facilitar la demostración.

Resultado: cada rol realiza lo autorizado y recibe denegación al intentar acciones ajenas a su alcance.

## 5. Catálogos, comunidad y códigos — V

Archivos: backend/core/auto_codes.py, local_api.py, community_api.py, neighbors.py, territories.py y módulos frontend correspondientes.

- [ ] Roles muestran su código estable; códigos automáticos no se duplican ante solicitudes simultáneas.
- [ ] Catálogos validan campos, relaciones, estados y longitudes en servidor.
- [ ] RUN normaliza formato y valida dígito cuando corresponde; no imponer RUN donde el acuerdo lo hace opcional.
- [ ] Vecinos, organizaciones y dirigentes mantienen relaciones y evitan duplicados según reglas acordadas.
- [ ] Desactivar una entidad conserva los vínculos e información históricos.
- [ ] Territorios y áreas disponibles corresponden a la delegación y cargo pertinentes.

Resultado: un cambio de nombre o estado del catálogo no reescribe la etiqueta histórica de un resultado cerrado.

## 6. Períodos y asignaciones individuales — V

Archivos: backend/core/period_api.py, period_support.py, goal_api.py, goal_models.py; frontend/assets/js/modules/asignaciones-metas.js.

- [ ] Año, número, inicio y fin forman un trimestre válido; Q4 termina el31/12 para un trimestre calendario completo.
- [ ] No duplicar períodos equivalentes; revisar conciliación histórica sin aplicación automática ciega.
- [ ] Guardar propuesta parcial no equivale a aprobar un plan.
- [ ] Aprobación explícita exige100 % según acuerdo vigente y autoridad autorizada.
- [ ] Cambios que alteran el plan invalidan aprobación cuando corresponde e incrementan versiones relacionadas.
- [ ] Solo asignaciones activas, aprobadas y del período/delegación correctos se ofrecen para captura y cálculo.
- [ ] Rechazar cantidades/pesos negativos, no numéricos o fuera de límites; evitar doble conteo de asignaciones.
- [ ] Períodos cerrados bloquean modificación y requieren reapertura autorizada con motivo.

Resultado: preparar→aprobar→capturar utiliza el mismo plan y sus cantidades/pesos conservados.

## 7. Captura de actividad y planilla — V

Archivos: backend/core/capture_form.py, registration_limits.py, domain_api.py, capture_followup.py; frontend/assets/js/modules/captura-unificada.js y operacion.js.

- [ ] La meta elegida pertenece al autor/contexto y está habilitada para la fecha real.
- [ ] Campos obligatorios, fechas futuras y ventana de registro se validan en servidor.
- [ ] Verificar regla de tres fechas y cupo de siete candidatas según alcance acordado; no confundirla con recomendación de carga del tubo.
- [ ] Doble clic y reintento no crean duplicados; conservar protección transaccional/idempotencia implementada.
- [ ] Si falla una parte de la captura vinculada, no queda actividad parcial sin su relación requerida.
- [ ] Borradores conservan el contenido y solo los actores autorizados los completan.
- [ ] Actividades aprobadas no se modifican mediante rutas alternativas, derivación o actualización genérica.
- [ ] Filtros provenientes de tarjetas se inicializan en el listado y usan la misma fecha/conjunto de registros.

Resultado: captura real→listado→detalle muestra un único registro íntegro, con vínculos e historial.

## 8. Evidencias y decisión de ponderación — V

Archivos: backend/core/evidence.py, weight_review.py, domain_models.py, performance.py; pantallas de evidencias y validación.

- [ ] Adjuntar, descargar y revisar archivos exige permisos y alcance correcto.
- [ ] Validar tamaño/tipos admitidos y nombres; errores de almacenamiento no producen aprobación falsa.
- [ ] Probar Pendiente, Aprobada y pondera, Aprobada y no pondera, Solicitud de antecedentes, Rechazada y Anulada.
- [ ] Aprobar un archivo no aprueba automáticamente la actividad.
- [ ] La corrección conserva revisión y archivo anterior mediante versionado.
- [ ] Ponderación de coordinaciones se prueba desde snapshot generado por captura normal, no uno fabricado para pasar la prueba.
- [ ] Decisión explícita no elimina motivos independientes válidos, controles de evidencia ni restricciones temporales acordadas.
- [ ] Ver aporte explica por qué una actividad suma, no suma o supera el tope.

Resultado: registro→evidencia→revisión→semáforo produce el aporte esperado y conserva trazabilidad.

## 9. Calendarios, ausencias y semáforo — V

Archivos: backend/core/absences.py, absence_api.py, performance.py; frontend/assets/js/modules/ausencias.js.

- [ ] Sin calendario se informa sin evaluación, no un porcentaje inventado.
- [ ] Jornadas completas/medias, feriados y ausencias superpuestas se descuentan correctamente.
- [ ] Ausencias fuera de días previstos no descuentan dos veces; fechas válidas dentro del contexto.
- [ ] Solo las metas marcadas como prorrateables se ajustan según política acordada.
- [ ] Mantener precisión interna; redondear para mostrar, no antes de comparar umbrales.
- [ ] Tope120 % limita aporte matemático, conserva registros y no compensa otras metas.
- [ ] Leyenda y colores proceden de la misma regla del servidor: naranjo al70 % del objetivo al día.
- [ ] Probar antes del inicio, durante el trimestre, al cierre, cero jornadas y sin disponibilidad.

Casos de control: meta100,peso40 %,10 unidades válidas→10 % de cumplimiento y4 puntos de aporte. Meta100 con130 válidas→aporte reconocido120, exceso10 y48 puntos. Meta prorrateable100,20 jornadas previstas y15 disponibles→meta ajustada75;15 válidas→20 % y8 puntos si peso40 %. Para objetivo al día50 %, verde≥50 %,naranjo≥35 % y rojo<35 %. Estos son ejemplos de cálculo, no nuevos datos productivos.

## 10. Dashboard personal y colectivo — P1/P2

Archivos: backend/core/personal_progress.py y collective.py; frontend/assets/js/components/personal-progress.js y modules/colectivo.js.

- [ ] P1: añadir solicitudes por estado y vencimientos delegacionales pedidos por RC13; aplicar permisos, período y área y permitir abrir detalle.
- [ ] P1: mostrar fecha/hora de generación en el tablero colectivo.
- [ ] P2: el título Evolución trimestral del cumplimiento debe corresponder a un porcentaje calculado; si solo se cuentan actividades, rotularlo como evolución de actividades aprobadas que ponderan.
- [ ] No mezclar conteos operativos con aporte reconocido ni presentar personas sin evaluación como0 %.
- [ ] Mantener distinción de registros pendientes de todo el historial frente al avance del período seleccionado.
- [ ] Verificar promedio diario, último registro y reclamos/felicitaciones, aclarando el período de cada indicador.
- [ ] Tarjeta→listado→XLSX utiliza filtros equivalentes y datos autorizados.
- [ ] Definir quién integra la población evaluable; no exigir metas a cuentas de consulta por existir en la lista de usuarios.

Resultado: cada cifra tiene definición, alcance, fecha, origen y detalle coherentes.

## 11. Hitos — P1

Archivos: backend/core/milestone_api.py, milestone_models.py, personal_progress.py, collective.py; frontend/assets/js/modules/hitos.js.

- [ ] P1 confirmado: en período futuro utilizar como mínimo max(hoy,inicio_del_período), no únicamente hoy. Aplicar en consultas personales y colectivas.
- [ ] Añadir la regresión: consultando enero–marzo2027, un hito del15/12/2026 no aparece.
- [ ] Excluir fechas posteriores al fin del período y mantener filtros de responsables/área/delegación.
- [ ] Períodos pasados se rotulan históricos; no llamarlos próximos vigentes.
- [ ] Validar rango de fechas, responsables, periodicidad y transiciones conforme al flujo existente.
- [ ] Probar hitos próximos, vencidos, finalizados/cancelados y su asociación a actividades sin duplicar trabajo.

Resultado: una selección trimestral no mezcla hitos de otros períodos y las vistas históricas son explícitas.

## 12. Tubo de trabajo y compromisos — V

Archivos: backend/core/tracking.py, tracking_models.py, kpis.py, capture_followup.py; frontend/assets/js/modules/tubo-conectado.js.

- [ ] Vincular la actividad/solicitud original sin copiarla como otro hecho independiente.
- [ ] Registrar compromiso futuro sin inventar actividad ya ejecutada.
- [ ] Responsable y plazos obligatorios donde corresponda; control de edición de responsable y excepciones autorizadas.
- [ ] Reasignación exige motivo y auditoría; concurrencia con versión obsoleta rechazada.
- [ ] Diferenciar Realizado, Cerrado y No aplica con resultado y justificación según flujo.
- [ ] Vencidos excluye estados realizados/cerrados/no aplicables en tarjeta, alerta, listado y reporte.
- [ ] Probar búsqueda por código/RUN/nombre con normalización, filtros combinados, paginación y sin resultados.

Resultado: solicitud→asignación→seguimiento→realizado→cierre conserva responsable, fechas e historia.

## 13. Gestión social — V

Archivos: backend/core/excel_api.py, local_api.py, capture_form.py; frontend/assets/js/modules/casos-sociales.js e ingreso-atencion.js.

- [ ] Identificar caso y beneficiario y vincular sus gestiones sin duplicados.
- [ ] Probar primera, segunda y tercera gestión, visita, informe, beneficio, derivación y resultado según el caso real.
- [ ] Fechas de ingreso, visita programada/realizada, informe y beneficio mantienen significado propio.
- [ ] Calcular los cuatro intervalos con fechas correspondientes; mostrar no calculable cuando falten datos o sean inconsistentes.
- [ ] Cierre explícito sin informe no fabrica fecha de informe ni beneficio.
- [ ] Caso cerrado rechaza nuevas gestiones por ruta social y captura unificada; no deja actividad parcial.
- [ ] Mostrar estado y cierre en listado/detalle/Excel; preservar anexos, resultado e historial.

Resultado: expediente completo o cerrado por orientación explica qué ocurrió sin completar fechas ficticias.

## 14. Cartas — V

Archivos: backend/core/letter_models.py, letter_urls.py, letter_reservation.py y API de cartas; frontend/assets/js/modules/cartas.js.

- [ ] Código único y número original conservado cuando corresponda.
- [ ] Fechas, remitente, asunto, delegación y responsables validados.
- [ ] Probar los seis estados definidos y sus transiciones autorizadas.
- [ ] Derivaciones, documentos, seguimiento y pronunciamiento final quedan vinculados.
- [ ] Buscar/filtrar/exportar respeta alcance; documentos privados no son públicos por copiar su URL.
- [ ] Cancelación o cierre no elimina evidencia ni permite edición no autorizada.

Resultado: ingreso→derivación→seguimiento→respuesta→cierre se demuestra con datos persistidos.

## 15. Reclamos, felicitaciones, alertas y auditoría — V

Archivos: backend/core/congratulations_api.py, matrix_models.py, closure_api.py; frontend/assets/js/modules/reclamos.js, alertas.js y auditoria-local.js.

- [ ] Validar autor, fecha, clase, funcionario relacionado y alcance.
- [ ] Reclamos/felicitaciones se muestran según período y permisos; no modifican la fórmula de metas sin requerimiento aprobado.
- [ ] Alertas llevan al registro real y excluyen falsos vencidos.
- [ ] Crear, modificar, revisar, reasignar, cerrar y reabrir deja actor, fecha y cambios relevantes.
- [ ] Auditoría no registra claves, códigos de recuperación ni archivos privados completos.

Resultado: puede explicarse quién hizo cada cambio y por qué aparece cada alerta.

## 16. Cierre trimestral e historia — V

Archivos: backend/core/closure_api.py, closure_workflow.py, closure_models.py, catalog_history.py y collective.py.

- [ ] Cerrar conserva asignaciones, reglas, disponibilidad y resultados necesarios para consulta histórica.
- [ ] Todas las rutas que alteran datos computables respetan el cierre, incluidas derivaciones y APIs alternativas.
- [ ] Cambiar catálogo, cargo o equipo actual no reescribe resultados conservados.
- [ ] Reapertura requiere autoridad, motivo, control de versión y auditoría.
- [ ] Diferenciar resultados congelados de información operativa histórica consultada en vivo.

Resultado: cerrar→consultar→cambiar catálogo actual mantiene el resultado cerrado; reapertura es explícita.

## 17. Reportes y rendimiento — E

Archivos: backend/core/excel_api.py, collective.py, local_api.py y exportadores de cada módulo.

- [ ] Excel contiene fecha/hora, período, delegación, filtros y contexto requerido; sin datos fuera de permisos.
- [ ] Verificar filas y cifras contra listado, abrir el archivo, comprobar legibilidad y valores interpretados como texto cuando corresponde.
- [ ] P1 evidencia: medir los5.000 registros y menos de2 segundos prometidos antes de sostener esa garantía. El JSON actual de diez peticiones colectivas no indica volumen de filas.
- [ ] Ensayar carga representativa y concurrencia en entorno autorizado: datos ficticios, endpoint, commit, volumen, tiempos/percentiles, errores y recursos.
- [ ] Si no cumple, optimizar consultas y generación y repetir; o negociar y documentar límite compatible con los requisitos.
- [ ] No afirmar exportación batch disponible si solo existe una recomendación de implementarla.

Resultado: capacidad declarada coincide con lo medido; conservar fallos originales y repetición tras corregir.

## 18. Interfaz y errores — V/P2

Archivos: frontend/assets/js/api-local.js, components/, modules/, frontend/assets/css/ y frontend/pages/.

- [ ] Mensajes en español, campos con etiquetas y errores visibles; foco y navegación por teclado utilizables.
- [ ] Formularios y tablas usables en escritorio/móvil, sin botones fuera de alcance.
- [ ] Mostrar carga, vacío, error y expiración de sesión; no confundir error del servidor con cero resultados.
- [ ] Rechazar doble envío mientras procesa y conservar datos ante errores recuperables.
- [ ] P2: versionar recursos automáticamente por entrega/hash; una fecha fija repetida no asegura actualización futura.
- [ ] Comprobar una sesión que tenía abierta la versión anterior sin depender de recarga forzada.

Resultado: el usuario puede entender, completar y corregir un recorrido sin depender de la consola técnica.

## 19. Producción, almacenamiento y recuperación — E/V

Archivos: backend/config/settings_production.py, deploy/aws/, backend/.env.example y deploy/aws/.env.example.

- [ ] DEBUG deshabilitado, hosts/orígenes configurados, HTTPS operativo y cookies de sesión adecuadas al despliegue.
- [ ] Variables privadas y permisos de archivos/servicios configurados sin publicar secretos.
- [ ] /api/version/ identifica el commit entregado y /api/health/ responde; comprobar además flujos reales y archivos privados.
- [ ] Probar reinicio de servicios y persistencia; no usar servidor de desarrollo para entrega AWS.
- [ ] P1 evidencia: recuperar desde respaldo almacenado en entorno aislado base y archivos; iniciar servicio, acceder, consultar y descargar una evidencia privada.
- [ ] Comparar contenido mediante checksums/hashes apropiados además de conteos.
- [ ] Medir recuperación completa, no solo importación SQL. Expresar pérdida potencial desde antigüedad/frecuencia del respaldo; el ensayo actual no acredita por sí solo RPO operativo cero.
- [ ] Probar rollback con código y migraciones compatibles; tener procedimiento antes de necesitarlo.

Resultado: restauración utilizable y procedimiento reproducible con entorno, fecha, versión y resultados.

## 20. Regresión, documentación técnica y congelamiento — V

- [ ] Ejecutar pruebas dirigidas después de cada corrección y suite completa al integrar la versión final.
- [ ] Desde entorno de pruebas configurado: python manage.py check; python manage.py makemigrations --check --dry-run; python manage.py test core --noinput.
- [ ] Las pruebas documentales actuales usan rutas relativas a la raíz del repositorio. Ejecutarlas con esa raíz como directorio de trabajo (manage.py puede invocarse mediante backend/manage.py), o corregirlas para resolver rutas desde la ubicación del proyecto. No confundir un fallo de carpeta de ejecución con fallo funcional.
- [ ] Conservar salida completa, commit, entorno, cantidad de casos y fallos. No ocultar expectedFailure ni reemplazar protocolo por un conteo.
- [ ] Añadir al repositorio la regresión independiente del hito futuro: las774 pruebas existentes aprobaron en la revisión previa y el caso adicional falló.
- [ ] Actualizar README backend: todavía contiene referencias a fallo esperado heredado y ausencia de motor que no describen el estado actual.
- [ ] Conciliar39/101 tablas y latencias del acta con el JSON de origen; identificar entornos distintos si esa es la causa.
- [ ] Trazabilidad por requisito→función/interfaz→prueba→resultado→evidencia→responsable, con las90 tareas y71 funciones dentro de su alcance acordado.
- [ ] Probar recorridos completos con los seis roles y cuentas ficticias; no compartir las contraseñas en material público.
- [ ] Desplegar versión identificada, comprobar AWS, preparar cuentas y datos y tomar capturas finales.
- [ ] Congelar versión para la exposición: no modificar código durante ella. Si se corrige antes, repetir controles afectados y actualizar evidencias.
- [ ] Ensayar demostración máxima15 minutos; todos explican cualquier módulo. Manuales, diapositivas e informe describen la misma versión.

Resultado: código, datos, AWS, pruebas, README, informe y presentación forman una entrega coherente.

## Review Focus

1. Trimestre futuro con hito de otro trimestre: regresión de la sección11.
2. Aprobación de coordinación con snapshot real y respaldo faltante: sección8 conserva controles independientes.
3. Doble captura/cierre social durante reintento: secciones7 y13 prueban integridad atómica.
4. Cambio de delegación/identificador al exportar o descargar: secciones4 y17 prueban aislamiento.
5. Recuperación desde respaldo con archivos privados y nueva versión: sección19 prueba servicio completo, no solo SQL.

## Orden de ejecución recomendado

Primero resolver P1 de hitos y dashboard. Después asegurar coherencia de cálculos, filtros y estados mediante regresiones significativas. Ejecutar recorridos integrales y completar configuración. Medir exportaciones y recuperación y ajustar garantías. Automatizar caché y pulir interfaz. Finalmente desplegar, comprobar, congelar versión y producir evidencias definitivas para el informe y defensa. No esperar al final para guardar resultados de pruebas.
