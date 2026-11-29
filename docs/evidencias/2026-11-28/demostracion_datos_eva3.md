# Informe de Preparación y Carga de Datos de Demostración: DEMO-EVA3

**Sistema de Gestión de Resultados (SGR)**  
**Fecha:** 29 de noviembre de 2026  
**Delegación de Demostración:** `D01` (Centro — prueba, id=9)  
**Período de Evaluación:** `Octubre – Diciembre 2026` (id=3, 66 días laborales estándar)  
**Versión de Código (Commit):** `48e1c54`  
**Pruebas de Regresión:** 777 pruebas ejecutadas y aprobadas (100% OK)

---

## 1. Cuentas de Acceso por Rol (Demostración de Permisos)

Todas las cuentas pertenecen a la delegación activa **D01 (Centro — prueba)** y comparten la contraseña estándar:
`Sgr2026!Demo`

| Usuario | Rol en SGR | Propósito en Demostración |
|---|---|---|
| `admin.qa` | Administrador | Acceso total a configuración, tablero colectivo, auditoría y catálogos. |
| `delegado.qa` | Delegado | Consulta y gestión delegacional, supervisión de equipo y tablero colectivo. |
| `coordinador.qa` | Coordinador | Gestión de actividades y compromisos a nivel de coordinación. |
| `funcionario1.qa` | Funcionario | Registro de atenciones, actividades, ausencias y consulta de semáforo personal. |
| `verificador.qa` | Verificador | Revisión y aprobación de actividades y evidencias ciudadanas. |
| `consulta.qa` | Consulta | Vista de solo lectura para auditoría y seguimiento general. |

---

## 2. Casos de Funcionarios Evaluados en GESTOR SOCIAL

Cada caso está configurado bajo el área **GESTOR SOCIAL** con la meta individual de 10 atenciones (`DEMO-EVA3-ITEM` / `Atención y Orientación Social`):

### Caso A: Cumplimiento Alto con Tope al 120 % (`demo_eva3_a`)
- **Nombre:** Ana DEMO-EVA3-A
- **Calendario Laboral:** 66 días previstos (Lun–Vie jornada completa).
- **Ausencias:** 0 días.
- **Días Disponibles:** 66 días (100% disponibilidad).
- **Meta Ajustada:** 10.00 atenciones.
- **Actividades Registradas:** 13 actividades (todas en estado *Aprobada y pondera*).
- **Resultado Semáforo:**
  - **Válidas:** 13
  - **Reconocidas para la meta:** 12.00 (tope exacto del 120%)
  - **Exceso no reconocido (conservado en base):** 1.00
  - **Cumplimiento:** **120.00 %**
  - **Color Semáforo:** **Verde**

### Caso B: Cumplimiento Intermedio (`demo_eva3_b`)
- **Nombre:** Bernardo DEMO-EVA3-B
- **Calendario Laboral:** 66 días previstos.
- **Ausencias:** 0 días.
- **Meta Ajustada:** 10.00 atenciones.
- **Actividades Registradas:** 8 actividades
  - 6 *Aprobadas y pondera*
  - 1 *Pendiente* (en revisión)
  - 1 *Rechazada* (observación administrativa)
- **Resultado Semáforo:**
  - **Válidas:** 6
  - **Reconocidas:** 6.00
  - **Cumplimiento:** **60.00 %**
  - **Color Semáforo:** **Naranjo**

### Caso C: Cumplimiento Bajo (`demo_eva3_c`)
- **Nombre:** Camila DEMO-EVA3-C
- **Calendario Laboral:** 66 días previstos.
- **Ausencias:** 0 días.
- **Meta Ajustada:** 10.00 atenciones.
- **Actividades Registradas:** 2 actividades (*Aprobadas y pondera*).
- **Resultado Semáforo:**
  - **Válidas:** 2
  - **Reconocidas:** 2.00
  - **Cumplimiento:** **20.00 %**
  - **Color Semáforo:** **Rojo**

### Caso D: Ajuste Proporcional por Ausencias (`demo_eva3_d`)
- **Nombre:** Daniel DEMO-EVA3-D
- **Calendario Laboral:** 66 días previstos con ítem marcado prorrateable.
- **Ausencias Registradas:** 15 días hábiles continuos de vacaciones legales autorizadas (02-11-2026 al 20-11-2026).
- **Días Disponibles:** 51 días hábiles ($66 - 15 = 51$, disponibilidad: 77.27%).
- **Meta Original:** 10.00 atenciones.
- **Meta Ajustada Proporcional:** $10.00 \times \frac{51}{66} \approx \mathbf{7.73}$ atenciones.
- **Tope 120% de Meta Ajustada:** $7.73 \times 1.20 = 9.27$ atenciones.
- **Actividades Registradas:** 8 actividades válidas (*Aprobadas y pondera*).
- **Resultado Semáforo:**
  - **Reconocidas:** 8.00 atenciones.
  - **Cumplimiento:** $\frac{8.00}{7.73} \times 100 = \mathbf{103.53 \%}$.
  - **Color Semáforo:** **Verde**

### Caso Control: Funcionario Sin Evaluación (`demo_eva3_sin_eval`)
- **Nombre:** Esteban DEMO-EVA3-SinEval
- **Configuración:** Funcionario activo sin calendario laboral confirmado ni asignaciones de meta en el período.
- **Resultado Semáforo:** `None` / **Sin evaluación** (demuestra que el sistema no inventa metas ni arroja errores).

---

## 3. Tubo de Trabajo: 6 Compromisos

Todos asociados al sector *Sector Centro Histórico* y delegación `D01`:

1. **`DEMO-EVA3-T01`**: Reparación luminaria pública centro.
   - Estado: `Pendiente` | Fecha comprometida: `2026-11-26` (Vencido hace 3 días) $\rightarrow$ **Vencido**.
2. **`DEMO-EVA3-T02`**: Retiro de escombros pasaje Los Olivos.
   - Estado: `En proceso` | Fecha comprometida: `2026-11-28` (Vencido hace 1 día) $\rightarrow$ **Vencido**.
3. **`DEMO-EVA3-T03`**: Entrega de contenedores de reciclaje.
   - Estado: `Pendiente` | Fecha comprometida: `2026-12-02` (Dentro de +3 días) $\rightarrow$ **Próximo a vencer (7 días)**.
4. **`DEMO-EVA3-T04`**: Pintura comunitaria sede vecinal.
   - Estado: `En proceso` | Fecha comprometida: `2026-12-15` (Dentro de +16 días) $\rightarrow$ **En plazo regular**.
5. **`DEMO-EVA3-T05`**: Podas preventivas ramas en tendido.
   - Estado: `Realizado` | Fecha de cierre: `2026-11-27` $\rightarrow$ **Excluido de vencidos**.
6. **`DEMO-EVA3-T06`**: Instalación reductor de velocidad.
   - Estado: `Cerrado` | Fecha de cierre: `2026-11-27` $\rightarrow$ **Excluido de vencidos**.

---

## 4. Casos Sociales (Gestión Social y Expedientes)

1. **`DEMO-EVA3-S01` (Abierto en Seguimiento):**
   - Solicitante: María González (`11111111-1`).
   - Gestión 1: Orientación inicial para subsidio habitacional (`1RA GESTION`).
   - Gestión 2: Seguimiento de recopilación de documentos (`SEGUIMIENTO`).
   - Estado en sistema: **En atención inicial**.
2. **`DEMO-EVA3-S02` (Cerrado Explícito sin Beneficio y con Auditoría):**
   - Solicitante: Pedro Castillo (`22222222-2`).
   - Gestión 1: Consulta y orientación social (`1RA GESTION`).
   - Gestión 2: Cierre administrativo sin beneficio (`Cierre de caso: orientación completada sin beneficio`).
   - Fecha de cierre registrada: `2026-11-20`.
   - Fecha de informe: `None` (no se inventa fecha de entrega de informe).
   - Evento auditado: `EventoLocal` con acción `cerrar_sin_beneficio`.
   - Estado en sistema: **Cerrado**.

---

## 5. Cartas Ciudadanas, Reclamos y Felicitaciones

- **Cartas Ciudadanas:**
  - `DEMO-EVA3-CA01`: Ingresada (Junta de Vecinos N°4, Arreglo baches calle Prat).
  - `DEMO-EVA3-CA02`: Derivada a DIDECO (Club Adulto Mayor Renacer, Salón para actividades).
  - `DEMO-EVA3-CA03`: Finalizada con pronunciamiento favorable y fecha de cierre `2026-11-20` (Agrupación Ecológica Centro, Punto limpio móvil).
- **Reclamos y Felicitaciones:**
  - `DEMO-EVA3-REC01`: Reclamo (Vecino Juan Soto, Demora en retiro de podas).
  - `DEMO-EVA3-FEL01`: Felicitación (Vecina Carmen Morales, Excelente atención y orientación social).

---

## 6. Organizaciones Comunitarias e Hitos Institucionales

- **Organizaciones Comunitarias:**
  - `DEMO-EVA3-O01`: *Junta de Vecinos N°1 Centro Histórico* (Territorial, PJ-1001-DEMO, 150 socios activos).
  - `DEMO-EVA3-O02`: *Club Deportivo Centro Esperanza* (Funcional, PJ-1002-DEMO, 80 socios activos).
- **Hitos Institucionales (Demostración de Filtro Temporal):**
  - `DEMO-EVA3-H01`: *Asamblea de Presupuesto Participativo* (`2026-10-15`, Finalizado) $\rightarrow$ Concluido dentro del trimestre.
  - `DEMO-EVA3-H02`: *Feria Ciudadana de Servicios Sociales* (`2026-12-05`, En preparación) $\rightarrow$ **Aparece en "Próximos hitos vigentes"** del tablero colectivo.
  - `DEMO-EVA3-H03`: *Taller de Formación de Líderes Vecinales 2027* (`2027-01-20`, Planificado) $\rightarrow$ Futuro, fuera del período actual; no contamina el trimestre 2026-Q4.

---

## 7. Verificación del Tablero Colectivo (`/api/cumplimiento/colectivo/`)

- **Cumplimiento Colectivo Ponderado:** **74.22 %**
- **Semáforo Colectivo:** **Verde**
- **Evolución Semanal:** 14 intervalos semanales, totalizando 29 actividades ponderadas.
- **Tubo Solicitudes del Equipo:**
  - Total: 6
  - Vencidos: 2
  - Próximos 7 días: 1
  - Enlaces generados: rutas absolutas `/pages/tubo-trabajo.html?...` con sincronización de filtros.
- **Exportación Excel:** Operativa vía `/api/cumplimiento/colectivo/?periodo=3&area=GESTOR%20SOCIAL&export=1` (incluye fecha y hora exacta de emisión, filtros de área y período).

---

## 8. Comando de Carga y Reproducibilidad

El proceso es 100% reproducible e idempotente mediante el comando oficial de Django:
```bash
python manage.py cargar_datos_demo_eva3
```
Todos los registros creados o actualizados cuentan con el prefijo auditable `DEMO-EVA3-`, preservando intactos los datos de pruebas anteriores.
