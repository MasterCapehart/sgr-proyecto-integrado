# Backend SGR

## Preparación

Requiere Python 3.12 o posterior compatible con Django 5.2, MySQL 8 y las bibliotecas de compilación de mysqlclient correspondientes al equipo.

Desde la raíz del repositorio:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Si ya existe `.env`, conservarlo: no ejecutar la copia de plantilla sobre sus datos. Completar SECRET_KEY, DB_NAME, DB_USER, DB_PASSWORD, DB_HOST y DB_PORT con la configuración propia. No publicar `.env`.

## Base de datos

Crear una base MySQL vacía con codificación utf8mb4 y un usuario autorizado. Las migraciones Django son la fuente del esquema vigente. Los SQL históricos de docs son referencia; no mezclarlos indiscriminadamente con las migraciones.

Antes de actualizar una base existente, hacer un respaldo de sus datos. Revisar el plan y ejecutar:

```bash
python manage.py check
python manage.py showmigrations
python manage.py migrate --plan
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8010
```

Abrir http://127.0.0.1:8010/pages/login.html. Usar la cuenta creada, sin credenciales compartidas en Git. El superusuario permite configurar roles, delegaciones y usuarios desde las pantallas. El panel técnico /admin/ es de consulta para evitar omitir auditoría y control de versión. Configurar permisos y delegaciones autorizadas antes de crear cuentas operativas.

Esta entrega conserva la migración remota `0007_usuario_recuperacion_seguridad` y encadena a continuación la migración ampliada de la copia. No borrar migraciones ni usar --fake para resolver diferencias sin revisar el esquema real.

## Recuperación de contraseña

El correo destino es el registrado en cada usuario. `SGR_EMAIL_MODE=local` guarda mensajes en el buzón privado configurado por el proyecto; no envía mensajes reales. Para Gmail establecer `SGR_EMAIL_MODE=smtp` y completar EMAIL_HOST_USER, EMAIL_HOST_PASSWORD (contraseña de aplicación), DEFAULT_FROM_EMAIL y las variables TLS de .env.example. Cada instalación configura su propio remitente; nunca se publica la contraseña.

## Verificación

```bash
python manage.py test core --noinput
python manage.py makemigrations --check --dry-run
```

Las pruebas crean una base con prefijo test_; el usuario MySQL debe tener autorización sobre esa base temporal. Nunca ejecutar pruebas manuales destructivas en datos reales.

Las clases tests_legacy_crud, tests_acceso_permisos y tests_roles_usuarios conservan las regresiones del contrato anterior y usan exclusivamente URLs de prueba. No acreditan el contrato de producción actual. Las demás suites verifican la API integrada, incluidos aislamiento, permisos, cálculos ponderados y flujos operativos. La ejecución de cierre del 29/11/2026 registra 777 pruebas aprobadas, sin fallos ni errores. Incluye las regresiones del filtro de próximos siete días y del conteo semanal sin solapamientos. Ejecutar la suite desde la raíz del repositorio con `python backend/manage.py test core --noinput` cuando se incluyan pruebas que verifican archivos documentales mediante rutas relativas.

El servidor de desarrollo y el servicio estático incluidos son para uso local. El despliegue de producción se encuentra configurado en AWS EC2 (https://54.236.112.203/).

## Configuración AWS

El despliegue usa `config.settings_production`, dependencias en
`requirements-production.txt` y archivos operativos en `deploy/aws/`.
Las variables privadas se mantienen fuera de Git. Consultar `deploy/aws/README.md`
para las restricciones comprobadas y el estado del procedimiento.

## Períodos y motor de cálculos

Tras actualizar el código, ejecutar `python manage.py migrate`. En Administración → Períodos de gestión se crean calendarios con fechas reales y duración inclusiva (incluye años bisiestos). Cerrar y reabrir requieren permisos independientes, versión vigente y motivo; el cierre conserva los parámetros y bloquea modificaciones de metas. El historial conserva las capturas anteriores. El motor definitivo de metas y semáforos valida sumas de ponderación del 100 %, tope individual del 120 %, ajustes por disponibilidad laboral y ausencias, y semáforo al 70 % del objetivo al día.

Las nuevas metas seleccionan un calendario activo y abierto. El API admite también un código/nombre textual si identifica un único calendario existente. Las metas anteriores mantienen su texto y FK vacía hasta que un administrador las vincule expresamente: no se inventan fechas.

Para revisar duplicados históricos: `python manage.py conciliar_metas` (solo simula). Para aplicar: `python manage.py conciliar_metas --apply --usuario ADMIN --motivo "Motivo autorizado"`, con respaldo previo. Conserva filas y valores, marca la repetida inactiva y la vincula a la vigente, con auditoría. Solo decide automáticamente entre valores idénticos o una única activa; casos ambiguos o calendarios ya vinculados requieren revisión manual. Repetir el comando no duplica cambios.


### Demostración EVA3 reproducible

`python backend/manage.py cargar_datos_demo_eva3 --delegacion D01` resuelve el trimestre octubre–diciembre de 2026 por fechas, valida los seis roles y ejecuta una transacción completa. No elimina registros ni cambia claves de usuarios existentes. Para crear cuentas nuevas se requiere `SGR_DEMO_PASSWORD` mediante configuración privada; no incluirla en el repositorio ni en el informe.

`python backend/manage.py verificar_demo_eva3 --delegacion D01` compara cálculos y conteos mediante consultas de solo lectura y termina con error si hay discrepancias. No sustituye la prueba de ingreso ni la navegación. El ítem numérico sin archivo y los casos de respaldo obligatorio se mantienen separados.

La regresión ampliada del 29/11/2026 aprobó 787 pruebas en 105,480 segundos, incluidas diez pruebas de carga, conservación, transacción, cálculos y flujo de respaldos. El registro de ejecución se conserva como evidencia de esa versión; no constituye garantía de ausencia de defectos.
