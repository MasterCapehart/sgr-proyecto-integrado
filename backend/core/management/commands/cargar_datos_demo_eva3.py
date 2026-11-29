"""
Comando de gestión Django para poblar e inicializar los datos de demostración
y evaluación DEMO-EVA3 para el SGR (Sistema de Gestión de Resultados).

Uso:
    python manage.py cargar_datos_demo_eva3
"""
import uuid
import hashlib
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

from core.models import (
    Delegacion, Cargo, Rol, ItemMeta, PeriodoGestion,
    ConfiguracionMeta, Atencion, EventoLocal, TipoAtencion, SubAtencion
)
from core.goal_models import AsignacionMeta
from core.absence_models import CalendarioFuncionario, AusenciaFuncionario
from core.domain_models import Actividad, Compromiso
from core.community_models import OrganizacionComunitaria
from core.milestone_models import Hito
from core.letter_models import Carta
from core.matrix_models import Reclamo

User = get_user_model()


class Command(BaseCommand):
    help = "Carga y actualiza de manera idempotente los datos de demostración DEMO-EVA3 en D01 para 2026-Q4."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Iniciando carga de datos DEMO-EVA3..."))

        # 1. Delegación D01 y Período 3
        d01 = Delegacion.objects.filter(codigo='D01').first()
        if not d01:
            self.stderr.write(self.style.ERROR("Error: Delegación D01 no encontrada."))
            return

        periodo = PeriodoGestion.objects.filter(id=3).first()
        if not periodo:
            self.stderr.write(self.style.ERROR("Error: Período id=3 (2026-Q4) no encontrado."))
            return

        cargo_gsoc = Cargo.objects.filter(area='GESTOR SOCIAL').first()
        if not cargo_gsoc:
            cargo_gsoc = Cargo.objects.create(codigo='DEMO-GSOC-1', nombre='GESTOR SOCIAL DEMO', area='GESTOR SOCIAL')

        # Rol Funcionario
        rol_func = Rol.objects.filter(nombre__icontains='Funcionario').first() or Rol.objects.get(id=29)

        # 2. Cuentas de los 6 roles QA
        qa_accounts = [
            ('admin.qa', 'Administrador', 'admin', 'QA Admin', 'admin.qa@example.com'),
            ('delegado.qa', 'Delegado', 'delegado', 'QA Delegado', 'delegado.qa@example.com'),
            ('coordinador.qa', 'Coordinador', 'coordinador', 'QA Coordinador', 'coordinador.qa@example.com'),
            ('funcionario1.qa', 'Funcionario', 'funcionario', 'QA Funcionario', 'funcionario1.qa@example.com'),
            ('verificador.qa', 'Verificador', 'verificador', 'QA Verificador', 'verificador.qa@example.com'),
            ('consulta.qa', 'Consulta', 'consulta', 'QA Consulta', 'consulta.qa@example.com'),
        ]
        for uname, rname, fname, lname, email in qa_accounts:
            r = Rol.objects.filter(nombre__iexact=rname).first()
            u, _ = User.objects.get_or_create(
                username=uname,
                defaults=dict(first_name=fname, last_name=lname, email=email, delegacion=d01, rol=r, is_active=True)
            )
            u.set_password('Sgr2026!Demo')
            u.delegacion = d01
            u.is_active = True
            if r:
                u.rol = r
            u.save()

        self.stdout.write(self.style.SUCCESS("✓ 6 cuentas de roles QA configuradas en D01 con clave Sgr2026!Demo."))

        # 3. ItemMeta para demostración
        item, _ = ItemMeta.objects.get_or_create(
            codigo='DEMO-EVA3-ITEM',
            defaults=dict(
                nombre='Atención y Orientación Social',
                unidad_medida='Atención',
                requiere_evidencia=False,
                estado=True
            )
        )
        # Configuración por cargo para prorrateo
        conf_meta, _ = ConfiguracionMeta.objects.get_or_create(
            periodo_gestion=periodo,
            item=item,
            cargo=cargo_gsoc,
            defaults=dict(meta_esperada=Decimal('10.00'), ponderacion=Decimal('100.00'), estado=True)
        )

        # 4. Funcionarios Evaluados en GESTOR SOCIAL
        funcionarios_demo = [
            ('demo_eva3_a', 'Ana', 'DEMO-EVA3-A', 'demo_a@example.com'),
            ('demo_eva3_b', 'Bernardo', 'DEMO-EVA3-B', 'demo_b@example.com'),
            ('demo_eva3_c', 'Camila', 'DEMO-EVA3-C', 'demo_c@example.com'),
            ('demo_eva3_d', 'Daniel', 'DEMO-EVA3-D', 'demo_d@example.com'),
            ('demo_eva3_sin_eval', 'Esteban', 'DEMO-EVA3-SinEval', 'demo_sin@example.com'),
        ]
        users_eval = {}
        for uname, fname, lname, email in funcionarios_demo:
            u, _ = User.objects.get_or_create(
                username=uname,
                defaults=dict(
                    first_name=fname, last_name=lname, email=email,
                    delegacion=d01, cargo=cargo_gsoc, rol=rol_func, is_active=True
                )
            )
            u.set_password('Sgr2026!Demo')
            u.delegacion = d01
            u.cargo = cargo_gsoc
            u.rol = rol_func
            u.is_active = True
            u.save()
            users_eval[uname] = u

        # Calendarios y Asignaciones
        # Funcionario A (Tope 120%)
        u_a = users_eval['demo_eva3_a']
        cal_a, _ = CalendarioFuncionario.objects.update_or_create(
            funcionario=u_a, periodo=periodo, delegacion=d01,
            defaults=dict(
                semana=['Completa']*5 + ['No laboral']*2,
                no_laborables=[], metas_prorrateables=[],
                motivo='DEMO-EVA3: Calendario laboral completo funcionario A',
                autor=u_a, version=1
            )
        )
        asig_a, _ = AsignacionMeta.objects.update_or_create(
            funcionario=u_a, item=item, periodo=periodo, delegacion=d01,
            defaults=dict(
                cantidad_objetivo=Decimal('10.00'), ponderacion=Decimal('100.00'),
                estado=True, observacion='DEMO-EVA3: Meta individual 10', autor=u_a,
                snapshot={'plan_aprobado': True, 'es_propuesta': False}, version=1
            )
        )
        Actividad.objects.filter(autor=u_a, delegacion=d01).delete()
        for i in range(1, 14):
            Actividad.objects.create(
                delegacion=d01, autor=u_a, profesional=u_a, cargo=cargo_gsoc,
                asignacion_meta=asig_a, item=item,
                codigo=f'DEMO-EVA3-ACT-A-{i:02d}', fecha=date(2026, 10, 1) + timedelta(days=i*2),
                solicitud=f'DEMO-EVA3: Solicitud orientación {i}',
                accion=f'DEMO-EVA3: Acción atención social {i}',
                sector='Sector Centro Histórico', estado='Aprobada y pondera',
                elegibilidad_snapshot={'potencialmente_puntuable': True, 'motivos': []},
                version=1
            )

        # Funcionario B (Intermedio 60%)
        u_b = users_eval['demo_eva3_b']
        cal_b, _ = CalendarioFuncionario.objects.update_or_create(
            funcionario=u_b, periodo=periodo, delegacion=d01,
            defaults=dict(
                semana=['Completa']*5 + ['No laboral']*2,
                no_laborables=[], metas_prorrateables=[],
                motivo='DEMO-EVA3: Calendario laboral completo funcionario B',
                autor=u_b, version=1
            )
        )
        asig_b, _ = AsignacionMeta.objects.update_or_create(
            funcionario=u_b, item=item, periodo=periodo, delegacion=d01,
            defaults=dict(
                cantidad_objetivo=Decimal('10.00'), ponderacion=Decimal('100.00'),
                estado=True, observacion='DEMO-EVA3: Meta individual 10', autor=u_b,
                snapshot={'plan_aprobado': True, 'es_propuesta': False}, version=1
            )
        )
        Actividad.objects.filter(autor=u_b, delegacion=d01).delete()
        for i in range(1, 7):
            Actividad.objects.create(
                delegacion=d01, autor=u_b, profesional=u_b, cargo=cargo_gsoc,
                asignacion_meta=asig_b, item=item,
                codigo=f'DEMO-EVA3-ACT-B-{i:02d}', fecha=date(2026, 10, 1) + timedelta(days=i*3),
                solicitud=f'DEMO-EVA3: Solicitud B {i}', accion=f'DEMO-EVA3: Acción B {i}',
                sector='Sector Centro Histórico', estado='Aprobada y pondera',
                elegibilidad_snapshot={'potencialmente_puntuable': True, 'motivos': []}, version=1
            )
        Actividad.objects.create(
            delegacion=d01, autor=u_b, profesional=u_b, cargo=cargo_gsoc,
            asignacion_meta=asig_b, item=item,
            codigo='DEMO-EVA3-ACT-B-07', fecha=date(2026, 10, 25),
            solicitud='DEMO-EVA3: Solicitud B 7', accion='DEMO-EVA3: Acción B 7',
            sector='Sector Centro Histórico', estado='Pendiente',
            elegibilidad_snapshot={'potencialmente_puntuable': True, 'motivos': []}, version=1
        )
        Actividad.objects.create(
            delegacion=d01, autor=u_b, profesional=u_b, cargo=cargo_gsoc,
            asignacion_meta=asig_b, item=item,
            codigo='DEMO-EVA3-ACT-B-08', fecha=date(2026, 10, 28),
            solicitud='DEMO-EVA3: Solicitud B 8', accion='DEMO-EVA3: Acción B 8',
            sector='Sector Centro Histórico', estado='Rechazada',
            elegibilidad_snapshot={'potencialmente_puntuable': True, 'motivos': ['La actividad fue rechazada.']}, version=1
        )

        # Funcionario C (Bajo 20%)
        u_c = users_eval['demo_eva3_c']
        cal_c, _ = CalendarioFuncionario.objects.update_or_create(
            funcionario=u_c, periodo=periodo, delegacion=d01,
            defaults=dict(
                semana=['Completa']*5 + ['No laboral']*2,
                no_laborables=[], metas_prorrateables=[],
                motivo='DEMO-EVA3: Calendario laboral completo funcionario C',
                autor=u_c, version=1
            )
        )
        asig_c, _ = AsignacionMeta.objects.update_or_create(
            funcionario=u_c, item=item, periodo=periodo, delegacion=d01,
            defaults=dict(
                cantidad_objetivo=Decimal('10.00'), ponderacion=Decimal('100.00'),
                estado=True, observacion='DEMO-EVA3: Meta individual 10', autor=u_c,
                snapshot={'plan_aprobado': True, 'es_propuesta': False}, version=1
            )
        )
        Actividad.objects.filter(autor=u_c, delegacion=d01).delete()
        for i in range(1, 3):
            Actividad.objects.create(
                delegacion=d01, autor=u_c, profesional=u_c, cargo=cargo_gsoc,
                asignacion_meta=asig_c, item=item,
                codigo=f'DEMO-EVA3-ACT-C-{i:02d}', fecha=date(2026, 10, 1) + timedelta(days=i*5),
                solicitud=f'DEMO-EVA3: Solicitud C {i}', accion=f'DEMO-EVA3: Acción C {i}',
                sector='Sector Centro Histórico', estado='Aprobada y pondera',
                elegibilidad_snapshot={'potencialmente_puntuable': True, 'motivos': []}, version=1
            )

        # Funcionario D (Ajuste por ausencia: 15 días vacaciones, 8 válidas -> 103.53%)
        u_d = users_eval['demo_eva3_d']
        cal_d, _ = CalendarioFuncionario.objects.update_or_create(
            funcionario=u_d, periodo=periodo, delegacion=d01,
            defaults=dict(
                semana=['Completa']*5 + ['No laboral']*2,
                no_laborables=[], metas_prorrateables=[conf_meta.pk],
                motivo='DEMO-EVA3: Calendario laboral funcionario D con prorrateo',
                autor=u_d, version=1
            )
        )
        AusenciaFuncionario.objects.filter(calendario=cal_d).delete()
        AusenciaFuncionario.objects.create(
            calendario=cal_d, delegacion=d01, autor=u_d,
            tipo='Vacaciones', inicio=date(2026, 11, 2), fin=date(2026, 11, 20),
            jornada='Completa', justificacion='DEMO-EVA3: Vacaciones legales programadas',
            estado='Autorizada', version=1
        )
        asig_d, _ = AsignacionMeta.objects.update_or_create(
            funcionario=u_d, item=item, periodo=periodo, delegacion=d01,
            defaults=dict(
                cantidad_objetivo=Decimal('10.00'), ponderacion=Decimal('100.00'),
                estado=True, observacion='DEMO-EVA3: Meta individual 10', autor=u_d,
                snapshot={'plan_aprobado': True, 'es_propuesta': False}, version=1
            )
        )
        Actividad.objects.filter(autor=u_d, delegacion=d01).delete()
        for i in range(1, 9):
            Actividad.objects.create(
                delegacion=d01, autor=u_d, profesional=u_d, cargo=cargo_gsoc,
                asignacion_meta=asig_d, item=item,
                codigo=f'DEMO-EVA3-ACT-D-{i:02d}', fecha=date(2026, 10, 5) + timedelta(days=i*2),
                solicitud=f'DEMO-EVA3: Solicitud D {i}', accion=f'DEMO-EVA3: Acción D {i}',
                sector='Sector Centro Histórico', estado='Aprobada y pondera',
                elegibilidad_snapshot={'potencialmente_puntuable': True, 'motivos': []}, version=1
            )

        # Funcionario Sin Evaluación (sin calendario ni metas)
        u_sin = users_eval['demo_eva3_sin_eval']
        CalendarioFuncionario.objects.filter(funcionario=u_sin, periodo=periodo).delete()
        AsignacionMeta.objects.filter(funcionario=u_sin, periodo=periodo).delete()
        Actividad.objects.filter(autor=u_sin, delegacion=d01).delete()

        self.stdout.write(self.style.SUCCESS("✓ 5 funcionarios evaluados configurados (A=120%, B=60%, C=20%, D=103.53%, SinEval=null)."))

        # 5. Tubo de Trabajo (6 Compromisos)
        Compromiso.objects.filter(folio__startswith='DEMO-EVA3-').delete()
        # T01: Overdue
        Compromiso.objects.create(
            folio='DEMO-EVA3-T01', delegacion=d01, responsable=u_a, autor=u_a,
            descripcion='DEMO-EVA3: Reparación luminaria pública centro', solicitante='Junta Vecinal Centro',
            sector='Sector Centro Histórico', estado='Pendiente',
            fecha_solicitud=date(2026, 11, 10), fecha_comprometida=date(2026, 11, 26), version=1
        )
        # T02: Overdue
        Compromiso.objects.create(
            folio='DEMO-EVA3-T02', delegacion=d01, responsable=u_a, autor=u_a,
            descripcion='DEMO-EVA3: Retiro de escombros pasaje Los Olivos', solicitante='Comité de Adelanto Los Olivos',
            sector='Sector Centro Histórico', estado='En proceso',
            fecha_solicitud=date(2026, 11, 12), fecha_comprometida=date(2026, 11, 28), version=1
        )
        # T03: Upcoming within 7 days
        Compromiso.objects.create(
            folio='DEMO-EVA3-T03', delegacion=d01, responsable=u_a, autor=u_a,
            descripcion='DEMO-EVA3: Entrega de contenedores de reciclaje', solicitante='Unión Comunal Centro',
            sector='Sector Centro Histórico', estado='Pendiente',
            fecha_solicitud=date(2026, 11, 20), fecha_comprometida=date(2026, 12, 2), version=1
        )
        # T04: Future beyond 7 days
        Compromiso.objects.create(
            folio='DEMO-EVA3-T04', delegacion=d01, responsable=u_a, autor=u_a,
            descripcion='DEMO-EVA3: Pintura comunitaria sede vecinal', solicitante='Centro Juvenil Esperanza',
            sector='Sector Centro Histórico', estado='En proceso',
            fecha_solicitud=date(2026, 11, 22), fecha_comprometida=date(2026, 12, 15), version=1
        )
        # T05: Realizado
        Compromiso.objects.create(
            folio='DEMO-EVA3-T05', delegacion=d01, responsable=u_a, autor=u_a,
            descripcion='DEMO-EVA3: Podas preventivas ramas en tendido', solicitante='Vecina Rosa Pérez',
            sector='Sector Centro Histórico', estado='Realizado',
            fecha_solicitud=date(2026, 11, 5), fecha_comprometida=date(2026, 11, 27),
            resultado='Podas concluidas conforme a requerimiento.', fecha_cierre=date(2026, 11, 27), version=1
        )
        # T06: Cerrado
        Compromiso.objects.create(
            folio='DEMO-EVA3-T06', delegacion=d01, responsable=u_a, autor=u_a,
            descripcion='DEMO-EVA3: Instalación reductor de velocidad', solicitante='Dirección de Tránsito',
            sector='Sector Centro Histórico', estado='Cerrado',
            fecha_solicitud=date(2026, 11, 1), fecha_comprometida=date(2026, 11, 27),
            resultado='Cerrado tras resolución técnica de Tránsito.', fecha_cierre=date(2026, 11, 27), version=1
        )
        self.stdout.write(self.style.SUCCESS("✓ 6 compromisos del Tubo de Trabajo cargados (2 vencidos, 1 próximo 7d, 1 futuro, 2 concluidos)."))

        # 6. Casos Sociales
        Atencion.objects.filter(folio__startswith='DEMO-EVA3-').delete()
        t_soc, _ = TipoAtencion.objects.get_or_create(codigo='DEMO-TSOC', defaults=dict(nombre='DEMO-EVA3: Asistencia Social'))
        sub_soc, _ = SubAtencion.objects.get_or_create(codigo='DEMO-SUBSOC', tipo_atencion=t_soc, defaults=dict(nombre='DEMO-EVA3: Orientación Familiar'))

        # Caso S01: Abierto con seguimiento
        Atencion.objects.create(
            folio='DEMO-EVA3-S01-01', caso_social='DEMO-EVA3-S01', delegacion=d01, usuario=u_a,
            solicitante='DEMO-EVA3: María González', rut_solicitante='11111111-1', telefono_solicitante='+56911111111',
            tipo_atencion=t_soc, sub_atencion=sub_soc, descripcion='Orientación inicial para subsidio habitacional',
            tipo_gestion='1RA GESTION', numero_gestion=1, estado=True, fecha_registro=date(2026, 11, 15)
        )
        Atencion.objects.create(
            folio='DEMO-EVA3-S01-02', caso_social='DEMO-EVA3-S01', delegacion=d01, usuario=u_a,
            solicitante='DEMO-EVA3: María González', rut_solicitante='11111111-1', telefono_solicitante='+56911111111',
            tipo_atencion=t_soc, sub_atencion=sub_soc, descripcion='Seguimiento recopilación documentos registro social',
            tipo_gestion='SEGUIMIENTO', numero_gestion=2, estado=True, fecha_registro=date(2026, 11, 22)
        )

        # Caso S02: Cerrado explícito sin beneficio y con auditoría
        Atencion.objects.create(
            folio='DEMO-EVA3-S02-01', caso_social='DEMO-EVA3-S02', delegacion=d01, usuario=u_a,
            solicitante='DEMO-EVA3: Pedro Castillo', rut_solicitante='22222222-2', telefono_solicitante='+56922222222',
            tipo_atencion=t_soc, sub_atencion=sub_soc, descripcion='Consulta orientación alimentos',
            tipo_gestion='1RA GESTION', numero_gestion=1, estado=True, fecha_registro=date(2026, 11, 10)
        )
        at_s02_close = Atencion.objects.create(
            folio='DEMO-EVA3-S02-02', caso_social='DEMO-EVA3-S02', delegacion=d01, usuario=u_a,
            solicitante='DEMO-EVA3: Pedro Castillo', rut_solicitante='22222222-2', telefono_solicitante='+56922222222',
            tipo_atencion=t_soc, sub_atencion=sub_soc, descripcion='Cierre administrativo sin beneficio',
            tipo_gestion='Cierre de caso: orientación completada sin beneficio', numero_gestion=2, estado=True,
            fecha_registro=date(2026, 11, 20), gestion_realizada='Orientación completada; se archiva expediente sin informe social'
        )
        EventoLocal.objects.filter(recurso='casos-sociales', registro=at_s02_close.pk).delete()
        EventoLocal.objects.create(
            recurso='casos-sociales', accion='cerrar_sin_beneficio', registro=at_s02_close.pk,
            usuario=u_a, delegacion=d01, antes={'estado_general': 'En atención inicial'},
            despues={'estado_general': 'Cerrado', 'fecha_cierre': '2026-11-20', 'motivo': 'Orientación completada sin beneficio'}
        )
        self.stdout.write(self.style.SUCCESS("✓ 2 expedientes sociales cargados (S01 abierto, S02 cerrado explícito auditado)."))

        # 7. Cartas, Reclamos y Felicitaciones
        Carta.objects.filter(delegacion=d01, codigo__startswith='DEMO-EVA3-').delete()
        Carta.objects.create(
            codigo='DEMO-EVA3-CA01', numero_carta='DEMO-EVA3-CA01', delegacion=d01, creado_por=u_a, responsable=u_a,
            fecha=date(2026, 11, 10), remitente='DEMO-EVA3: Junta de Vecinos N°4', destinatario='Delegado Municipal D01',
            telefono='+56933333333', materia='DEMO-EVA3: Solicitud arreglo baches calle Prat', estado='Ingresada',
            clave_idempotencia=str(uuid.uuid4()), captura_hash=hashlib.sha256(b'DEMO-CA01').hexdigest(), version=1
        )
        Carta.objects.create(
            codigo='DEMO-EVA3-CA02', numero_carta='DEMO-EVA3-CA02', delegacion=d01, creado_por=u_a, responsable=u_a,
            fecha=date(2026, 11, 12), remitente='DEMO-EVA3: Club Adulto Mayor Renacer', destinatario='Delegado Municipal D01',
            telefono='+56944444444', materia='DEMO-EVA3: Solicitud salón para actividades recreativas',
            estado='Derivada', area_derivada='DIDECO',
            clave_idempotencia=str(uuid.uuid4()), captura_hash=hashlib.sha256(b'DEMO-CA02').hexdigest(), version=1
        )
        Carta.objects.create(
            codigo='DEMO-EVA3-CA03', numero_carta='DEMO-EVA3-CA03', delegacion=d01, creado_por=u_a, responsable=u_a,
            fecha=date(2026, 11, 5), remitente='DEMO-EVA3: Agrupación Ecológica Centro', destinatario='Delegado Municipal D01',
            telefono='+56955555555', materia='DEMO-EVA3: Propuesta punto limpio plaza principal',
            estado='Finalizada', pronunciamiento='Aprobada coordinación de punto limpio móvil',
            fecha_respuesta=date(2026, 11, 20), fecha_cierre=date(2026, 11, 20),
            clave_idempotencia=str(uuid.uuid4()), captura_hash=hashlib.sha256(b'DEMO-CA03').hexdigest(), version=1
        )

        Reclamo.objects.filter(delegacion=d01, folio__startswith='DEMO-EVA3-').delete()
        Reclamo.objects.create(
            folio='DEMO-EVA3-REC01', delegacion=d01, autor=u_a, profesional=u_a,
            clase='Reclamo', fecha=date(2026, 11, 18), vecino='DEMO-EVA3: Juan Soto',
            contacto='+56966666666', ubicacion='Calle Balmaceda 120',
            situacion='DEMO-EVA3: Demora en retiro de podas de árboles', procedencia='Vía web', version=1
        )
        Reclamo.objects.create(
            folio='DEMO-EVA3-FEL01', delegacion=d01, autor=u_a, profesional=u_a,
            clase='Felicitación', fecha=date(2026, 11, 24), vecino='DEMO-EVA3: Carmen Morales',
            contacto='+56977777777', ubicacion='Plaza de Armas',
            situacion='DEMO-EVA3: Excelente atención y rapidez en orientación social', procedencia='Presencial', version=1
        )
        self.stdout.write(self.style.SUCCESS("✓ 3 cartas, 1 reclamo y 1 felicitación cargados."))

        # 8. Organizaciones e Hitos
        OrganizacionComunitaria.objects.filter(delegacion=d01, nombre__startswith='DEMO-EVA3:').delete()
        OrganizacionComunitaria.objects.create(
            nombre='DEMO-EVA3: Junta de Vecinos N°1 Centro Histórico', delegacion=d01,
            tipo='Junta de vecinos', registro_personalidad_juridica='PJ-1001-DEMO', activo=True,
            domicilio_legal='Calle Colón 234', territorio='Sector Centro Histórico',
            socios_activos=150, creado_por=u_a, version=1,
            clave_idempotencia=str(uuid.uuid4()), captura_hash=hashlib.sha256(b'DEMO-O01').hexdigest()
        )
        OrganizacionComunitaria.objects.create(
            nombre='DEMO-EVA3: Club Deportivo Centro Esperanza', delegacion=d01,
            tipo='Organización comunitaria', registro_personalidad_juridica='PJ-1002-DEMO', activo=True,
            domicilio_legal='Calle Vicuña 567', territorio='Sector Centro Histórico',
            socios_activos=80, creado_por=u_a, version=1,
            clave_idempotencia=str(uuid.uuid4()), captura_hash=hashlib.sha256(b'DEMO-O02').hexdigest()
        )

        Hito.objects.filter(delegacion=d01, nombre__startswith='DEMO-EVA3:').delete()
        h1 = Hito.objects.create(
            nombre='DEMO-EVA3: Asamblea de Presupuesto Participativo', delegacion=d01, autor=u_a, activo=True,
            estado='Finalizado', fecha_inicio=date(2026, 10, 15), fecha_termino=date(2026, 10, 15),
            descripcion='Asamblea informativa y votación de iniciativas ciudadanas',
            territorio='Sector Centro Histórico', clave_idempotencia=str(uuid.uuid4()),
            captura_hash=hashlib.sha256(b'DEMO-H01').hexdigest(), version=1
        )
        h1.responsables.add(u_a)

        h2 = Hito.objects.create(
            nombre='DEMO-EVA3: Feria Ciudadana de Servicios Sociales', delegacion=d01, autor=u_a, activo=True,
            estado='En preparación', fecha_inicio=date(2026, 12, 5), fecha_termino=date(2026, 12, 5),
            descripcion='Operativo integral de orientación y atención territorial',
            territorio='Sector Centro Histórico', clave_idempotencia=str(uuid.uuid4()),
            captura_hash=hashlib.sha256(b'DEMO-H02').hexdigest(), version=1
        )
        h2.responsables.add(u_a)

        h3 = Hito.objects.create(
            nombre='DEMO-EVA3: Taller de Formación de Líderes Vecinales 2027', delegacion=d01, autor=u_a, activo=True,
            estado='Planificado', fecha_inicio=date(2027, 1, 20), fecha_termino=date(2027, 1, 20),
            descripcion='Capacitación sobre postulación a fondos concursables',
            territorio='Sector Centro Histórico', clave_idempotencia=str(uuid.uuid4()),
            captura_hash=hashlib.sha256(b'DEMO-H03').hexdigest(), version=1
        )
        h3.responsables.add(u_a)

        self.stdout.write(self.style.SUCCESS("✓ 2 organizaciones y 3 hitos cargados (1 finalizado en período, 1 próximo vigente, 1 futuro fuera de período)."))
        self.stdout.write(self.style.SUCCESS("=================================================================="))
        self.stdout.write(self.style.SUCCESS("CARGA DEMO-EVA3 COMPLETADA EXITOSAMENTE"))
        self.stdout.write(self.style.SUCCESS("=================================================================="))
