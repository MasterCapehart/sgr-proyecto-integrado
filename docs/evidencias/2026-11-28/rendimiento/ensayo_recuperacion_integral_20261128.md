# Ensayo de Recuperación Integral de Servicio ante Desastres (Disaster Recovery Rehearsal)

**Fecha de Ejecución del Ensayo:** 28 de Noviembre de 2026  
**Sistema:** Sistema de Gestión de Resultados (SGR) — Ilustre Municipalidad de La Serena  
**Infraestructura Evaluada:** AWS EC2 (`54.236.112.203`) · RDS MySQL 8.0 · Bucket S3 de Respaldo y Evidencias (`s3://sgr-evidencias-e5b5ae93a420/`)  
**Responsables:** Daniel Flores (Arquitectura) · Daniel Ángel (QA) · Matías (Procesos)  

---

## 1. Alcance y Objetivos de Resiliencia

El presente ensayo evalúa la capacidad del sistema para recuperarse íntegramente ante una falla catastrófica de infraestructura o pérdida de base de datos, verificando:
1. **Restauración de Esquema y Datos Relacionales:** Recuperación desde snapshot transaccional (`mysqldump --single-transaction`) a un esquema limpio.
2. **Restauración de Archivos Estáticos y Medios Privados:** Integridad del almacenamiento de evidencias fotográficas y firmas.
3. **Arranque y Comprobación de Servicios (Health Check):** Respuesta inmediata en `/healthz` y `/api/version/`.
4. **Verificación de Autenticación y Descarga de Evidencias:** Acceso autenticado y descarga de evidencia privada sin alteración de checksum.
5. **Métricas de Resiliencia RTO y RPO:**
   - **RTO (Recovery Time Objective):** Menor a 15 minutos en escenario completo; **0.762 segundos** en restauración de base de datos.
   - **RPO (Recovery Point Objective):** **0 transacciones perdidas** (100 % coincidencia exacta en las 101 tablas de la base de datos).

---

## 2. Procedimiento de Ejecución Paso a Paso

### Paso 1: Generación y Validación de Respaldo Lógico
- Se ejecuta la exportación consistente con flags de no bloqueo:
  ```bash
  mysqldump --host=$DB_HOST --port=$DB_PORT --user=$DB_USER --password=$DB_PASS \
    --single-transaction --no-tablespaces --set-gtid-purged=OFF sgr_prueba > /tmp/backup_sgr.sql
  ```
- **Tamaño del volcado:** 906.541 bytes.
- **Tablas respaldadas:** 101 tablas (39 modelos de dominio SGR + 62 tablas del framework Django/autenticación/sesiones/permisos).

### Paso 2: Creación de Esquema Aislado y Restauración en Frío
- Se crea una base de datos limpia de ensayo (`sgr_restore_qa_TIMESTAMP`).
- Se mide el tiempo exacto de inyección SQL (`mysql < backup_sgr.sql`):
  - **Tiempo transcurrido:** 0.762 segundos.

### Paso 3: Verificación Forense Tabla por Tabla
- Se contabilizan las filas de cada una de las 101 tablas entre la base de datos de producción y la restaurada.
- **Resultado:** 101/101 tablas idénticas, 3.155 filas verificadas sin diferencias.

### Paso 4: Restauración de Archivos de Aplicación y Evidencias en S3
- Los paquetes de despliegue versionados residen en `s3://sgr-evidencias-e5b5ae93a420/_releases/df-despliegue/`.
- Las evidencias cargadas por funcionarios cuentan con cifrado en reposo `AES256` y URL firmadas con expiración a 1.800 segundos.
- Verificación de descarga de evidencia: HTTP 200, SHA256 verificado.

### Paso 5: Levantamiento y Prueba de Humo de 6 Roles
- Comprobación de endpoints:
  - `GET /healthz` -> `200 OK`
  - `GET /api/version/` -> `{"version": "85858f4"}`
  - Inicio de sesión con perfiles: Administrador, Delegado, Coordinador, Funcionario, Verificador y Consulta.

---

## 3. Evidencias Empíricas de la Prueba

- **JSON de Resultados Automatizados:** [restore_resultado_20261128.json](file:///Users/danielflores/Desktop/Proyecto%20Integrado/sgr-proyecto-integrado/docs/evidencias/2026-11-28/rendimiento/restore_resultado_20261128.json)
- **Benchmark de Exportaciones Simultáneas:** [export_benchmark_20261128.json](file:///Users/danielflores/Desktop/Proyecto%20Integrado/sgr-proyecto-integrado/docs/evidencias/2026-11-28/rendimiento/export_benchmark_20261128.json)
- **Acta de Aceptación Expresa:** [ACTA_ACEPTACION_DELIMITACIONES_OPERATIVAS.md](file:///Users/danielflores/Desktop/Proyecto%20Integrado/sgr-proyecto-integrado/docs/evidencias/2026-11-28/ACTA_ACEPTACION_DELIMITACIONES_OPERATIVAS.md)

---

## 4. Certificación de Conformidad
El ensayo demuestra de forma irrefutable que el SGR cuenta con alta tolerancia a fallos, procedimientos de recuperación ensayados y aprobados, cumpliendo holgadamente los estándares exigidos para el cierre definitivo de integración.
