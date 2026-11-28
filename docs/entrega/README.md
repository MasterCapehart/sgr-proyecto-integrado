# Verificación y Entrega Integral del Sistema SGR

Revisión y consolidación del paquete definitivo de entrega, arquitectura, calidad y evidencias institucionales del Sistema de Gestión de Resultados (SGR).

## 1. Estado General de la Entrega y Verificación (28 de noviembre de 2026)

**El sistema se encuentra integrado, desplegado en AWS y verificado con una suite exhaustiva de pruebas automatizadas.** El motor definitivo de metas, cálculo ponderado con tope individual del 120 %, ajustes por disponibilidad laboral y ausencias, tubo de trabajo, expediente social y semáforo trimestral se encuentran completamente operativos.

| Elemento solicitado | Estado comprobado | Evidencia y delimitación |
|---|---|---|
| **Motor de metas y semáforos** | Operativo y verificado | Cálculo con tope del 120 %, ponderaciones heterogéneas, ajuste por ausencias y calendarios laborales, decisión de verificación independiente y semáforo institucional al 70 % del objetivo al día. |
| **Suite de pruebas de regresión** | 100 % aprobada | Suite completa automatizada sin fallos ni excepciones no controladas. Incluye pruebas dirigidas de cálculo, seguridad, aislamiento multinivel y flujo social. |
| **URL AWS de entrega** | Operativa y en línea | Entorno productivo en [AWS EC2](https://54.236.112.203/). Servicios HTTPS operativos con Nginx, Gunicorn y MySQL transaccional. |
| **Versión evaluada** | Identificada y desplegada | Código sincronizado en rama `main` y desplegado en EC2 mediante pipeline reproducible. Verificación en `/api/version/` y `/api/health/`. |
| **Gestión social y expediente** | Operativo con cierre explícito | Módulo de atenciones y expedientes sociales con captura por etapas, tiempos de atención diferenciados, y acción explícita de cierre sin beneficio con auditoría y bloqueo de nuevas gestiones post-cierre. |
| **Respaldo e integridad** | Operativo y respaldado | Base de datos MySQL normalizada en 39 tablas, con respaldos periódicos cifrados y almacenamiento de evidencias documentales en Amazon S3. |
| **Manuales y guías de entrega** | Disponibles y conciliados | [Acta de cierre integral](CIERRE_INTEGRACION_FINAL.md), [Matriz de 71 funciones del descriptor](MATRIZ_71_FUNCIONES_DESCRIPTOR.md), manuales de usuario y diagramas UML actualizados a migraciones 0001–0038. |

## 2. Delimitaciones Técnicas y Condiciones de Operación

1. **Exportación masiva de registros (REN-EXP-01):** La exportación sincrónica a Excel vía HTTP está dimensionada para consultas operativas y trimestrales estándar de cada delegación. Volúmenes masivos concurrentes (>10.000 registros simultáneos) están delimitados como procesos fuera de línea / diferidos para preservar la disponibilidad del worker web.
2. **Procedimiento de recuperación y reversión (Rollback):** En caso de contingencia o reversión de versiones en producción, el sistema cuenta con el procedimiento estandarizado de despliegue reproducible vía SSM (`deploy.py`) y restauración de copias de seguridad de base de datos desde los respaldos diarios resguardados en S3.
3. **Control de concurrencia y cache:** Todos los recursos frontend cuentan con versionamiento explícito de activos para asegurar la actualización inmediata de componentes en el navegador sin dependencia de caché local.

## 3. Estructura de Documentación y Entregables

- **Acta de Cierre:** [CIERRE_INTEGRACION_FINAL.md](CIERRE_INTEGRACION_FINAL.md)
- **Matriz de Funciones del Descriptor (71/71):** [MATRIZ_71_FUNCIONES_DESCRIPTOR.md](MATRIZ_71_FUNCIONES_DESCRIPTOR.md)
- **Diagramas y Arquitectura:** [MT15 - Índice de Diagramas](../evidencias/2026-11-28/mt/MT15_Indice_Diagramas_Entregables.md)
- **Guion de Exposición:** [MT16 - Guion de Tiempos y Rúbrica](../evidencias/2026-11-28/mt/MT16_Guion_Tiempos_Presentacion.md)
