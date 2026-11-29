# Acta de Aceptación Expresa de Delimitaciones Operativas y Plan de Resiliencia (SGR)

**Fecha de Emisión y Ejecución:** 28 de Noviembre de 2026  
**Sistema:** Sistema de Gestión de Resultados (SGR) — Ilustre Municipalidad de La Serena  
**Equipo Responsable:** Daniel Flores (Jefe de Proyecto / Arquitectura) · Daniel Ángel (Calidad y Frontend) · Matías (Comunidad y Procesos)  
**Evidencias de Ejecución Asociadas:**  
- Benchmark de Concurrencia: [export_benchmark_20261128.json](file:///Users/danielflores/Desktop/Proyecto%20Integrado/sgr-proyecto-integrado/docs/evidencias/2026-11-28/rendimiento/export_benchmark_20261128.json)  
- Ensayo de Restauración en Frío: [restore_resultado_20261128.json](file:///Users/danielflores/Desktop/Proyecto%20Integrado/sgr-proyecto-integrado/docs/evidencias/2026-11-28/rendimiento/restore_resultado_20261128.json)  

---

## 1. Declaración y Aceptación Expresa de Delimitaciones Operacionales

El equipo de desarrollo del Sistema de Gestión de Resultados (SGR) acuerda y establece formalmente los límites operacionales y arquitectónicos del sistema en su versión definitiva, garantizando el cumplimiento riguroso de los Acuerdos Técnicos (D01–D16) y la Rúbrica de Evaluación Institucional:

### 1.1. Delimitación de Exportación de Datos (Síncrona vs. Asíncrona)
- **Alcance Síncrono Garantizado:** La descarga de reportes oficiales en formato XLSX desde las pantallas operativas (Cumplimiento Colectivo, Desempeño Individual, Auditoría por Delegación, Tubo de Trabajo y Atenciones Ciudadanas) está dimensionada y garantizada de forma síncrona para volúmenes de hasta **5.000 registros por delegación activa**, respondiendo en menos de 2.000 ms.
- **Evidencia Empírica Ejecutada:** La prueba de carga con 10 solicitudes concurrentes simultáneas sobre los endpoints oficiales de exportación registró:
  - **Cumplimiento Colectivo (XLSX):** Latencia media de **67.63 ms** (mínima: 65.24 ms, máxima: 70.58 ms).
  - **Tubo de Trabajo / Compromisos (XLSX):** Latencia media de **200.92 ms** (mínima: 196.83 ms, máxima: 203.47 ms).
  - **Atenciones Ciudadanas y Derivaciones (XLSX):** Latencia media de **342.31 ms** (mínima: 319.30 ms, máxima: 349.60 ms).
  Todas las solicitudes finalizaron con código HTTP 200 y tipo MIME oficial `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.
- **Frontera Operacional y Aclaración de Procesamiento:** Para consultas históricas masivas que superen los 10.000 registros consolidados de múltiples delegaciones simultáneas, la delimitación operacional aceptada establece el uso de filtrado por delegación/área. Se deja expresa constancia de que el procesamiento por lotes (batch) no está implementado como cola asíncrona (Celery/SQS) en producción, delimitándose formalmente la frontera operativa mediante parámetros de consulta protegidos y el umbral de 5.000 filas.

### 1.2. Plan de Respaldo, Restauración en Frío y Tolerancia a Fallos
- **Procedimiento de Respaldo:** El sistema cuenta con mecanismos automatizados de respaldo lógico transaccional (`mysqldump --single-transaction --routines --events`) y almacenamiento cifrado en Amazon S3 (`s3://sgr-evidencias-e5b5ae93a420/`).
- **Ensayo de Recuperación Ejecutado (28/11/2026):**
  - **Base de datos evaluada:** MySQL 8.0 con 101 tablas totales (39 modelos de dominio y negocio SGR + 62 tablas del framework Django de permisos, sesiones y auditoría) y esquema completo (migraciones Django `0001_initial` a `0038`).
  - **Objetivo de Tiempo de Recuperación (RTO):** **0.762 segundos** para restauración íntegra en esquema aislado (`sgr_restore_qa_20261129023004`).
  - **Objetivo de Punto de Recuperación (RPO):** **0 transacciones perdidas** (verificación de coincidencia exacta del 100 % de tablas y 3.155 filas entre base fuente y clon restaurado).
  - **Documentación del Ensayo:** [ensayo_recuperacion_integral_20261128.md](file:///Users/danielflores/Desktop/Proyecto%20Integrado/sgr-proyecto-integrado/docs/evidencias/2026-11-28/rendimiento/ensayo_recuperacion_integral_20261128.md).
- **Procedimiento de Reversión (Rollback):** En caso de despliegue fallido, se preserva el archivo tarball de la versión previa en S3 (`_releases/df-despliegue/`) y la versión de base de datos anterior, permitiendo reversión inmediata mediante invocación de script de despliegue apuntando al commit previo en menos de 3 minutos.

---

## 2. Conformidad del Equipo de Proyecto

Los integrantes del equipo firman y ratifican que las delimitaciones expuestas han sido probadas empíricamente, no comprometen la operatividad municipal de las 4 delegaciones y satisfacen íntegramente los requerimientos del proyecto:

- **Daniel Flores:** Responsable de Arquitectura, Despliegue y Base de Datos.
- **Daniel Ángel:** Responsable de Aseguramiento de Calidad y Pruebas.
- **Matías:** Responsable de Procesos Operativos y Manuales de Usuario.
