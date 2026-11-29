from .test_corrections_suite import CorrectionsSuiteTests
from .models import Actividad,Compromiso
from django.utils import timezone
from datetime import date,timedelta

class PdfComplianceAudit(CorrectionsSuiteTests):
    def activity(self,state='Aprobada y pondera'):
        return Actividad.objects.create(autor=self.func_d1,delegacion=self.d1,item=self.item2,fecha=date(2026,2,10),solicitud='Caso académico',accion='Gestión',sector='Centro',estado=state)
    def derive(self,a):
        self.client.force_login(self.func_d1)
        return self.client.post(f'/api/operacion/actividades/{a.pk}/derivacion/',{'_version':a.version,'destino':'Unidad de prueba','motivo':'Seguimiento de prueba','estado':'Pendiente'},content_type='application/json')
    def test_approved_activity_cannot_be_modified_by_derivation(self):
        r=self.derive(self.activity())
        self.assertIn(r.status_code,[400,403,409],'PDF §15: actividad aprobada no admite modificaciones; derivación fue aceptada')
    def test_closed_period_cannot_be_modified_by_derivation(self):
        a=self.activity('Pendiente');self.periodo.cerrado=True;self.periodo.save()
        r=self.derive(a)
        self.assertIn(r.status_code,[400,403,409],'PDF §15: cierre no puede eludirse derivando la actividad')
    def test_realizado_not_overdue_in_tube_kpi(self):
        self.r_func.permisos=self.r_func.permisos+['compromisos.ver'];self.r_func.save()
        Compromiso.objects.create(autor=self.func_d1,delegacion=self.d1,responsable=self.func_d1,descripcion='Caso académico realizado',sector='Centro',origen='Interno',estado='Realizado',fecha_comprometida=timezone.localdate()-timedelta(days=1))
        self.client.force_login(self.func_d1)
        r=self.client.get('/api/operacion/compromisos/')
        self.assertEqual(r.status_code,200,r.content)
        overdue=next(x['value'] for x in r.json()['kpis']['cards'] if x['key']=='vencidos')
        self.assertEqual(overdue,0,'Realizado excluido del filtro de vencidos pero incluido en su KPI')

    def test_dashboard_personal_indicadores_minimos(self):
        self.activity('Borrador')
        self.client.force_login(self.func_d1)
        r = self.client.get('/api/mi-progreso/')
        self.assertEqual(r.status_code, 200)
        data = r.json()['data']
        self.assertIn('ultimo_registro', data)
        self.assertIn('promedio_diario', data)
        self.assertIn('reclamos_felicitaciones', data)
        self.assertIn('hitos_proximos', data)
        self.assertIsNotNone(data['ultimo_registro'])

    def test_dashboard_colectivo_indicadores_y_export(self):
        self.client.force_login(self.admin)
        # Test JSON
        r = self.client.get(f'/api/cumplimiento/colectivo/?periodo={self.periodo.pk}')
        self.assertEqual(r.status_code, 200)
        data = r.json()['data']
        self.assertIn('metas_menor_cumplimiento', data)
        self.assertIn('hitos_proximos', data)
        self.assertIn('evolucion_trimestral', data)
        # Test Export
        r_exp = self.client.get(f'/api/cumplimiento/colectivo/?periodo={self.periodo.pk}&export=1')
        self.assertEqual(r_exp.status_code, 200)
        self.assertIn('application/vnd.openxmlformats', r_exp['Content-Type'])

    def test_expediente_social_campos_y_cierre(self):
        from .models import Atencion, TipoAtencion, SubAtencion
        tipo = TipoAtencion.objects.create(codigo='SOC1', nombre='Asistencia Social')
        sub = SubAtencion.objects.create(codigo='SUB1', nombre='Subsidio', tipo_atencion=tipo)
        atencion = Atencion.objects.create(
            folio='CASO-SOC-01-G1', solicitante='Juan Perez', rut_solicitante='12.345.678-5',
            tipo_atencion=tipo, sub_atencion=sub, descripcion='Solicitud inicial',
            delegacion=self.d1, usuario=self.func_d1, caso_social='CASO-SOC-01', numero_gestion=1,
            fecha_visita_programada=date(2026, 1, 10), fecha_visita_realizada=date(2026, 1, 12),
            fecha_entrega_informe=date(2026, 1, 15), fecha_entrega_beneficio=date(2026, 1, 20)
        )
        self.client.force_login(self.func_d1)
        r = self.client.get('/api/casos-sociales/')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        results = body.get('results') if 'results' in body else body.get('data', {}).get('results', [])
        caso = next(x for x in results if x['caso_social'] == 'CASO-SOC-01')
        self.assertEqual(caso['estado_general'], 'Cerrado')
        self.assertEqual(caso['resultado'], 'Beneficio entregado')
        self.assertIn('fecha_atencion', caso)
        self.assertEqual(caso['tiempos']['programacion_visita'], 2)
        self.assertEqual(caso['tiempos']['visita_informe'], 3)
        self.assertIsNotNone(caso['tiempos']['atencion_beneficio'])

    def test_evolution_excludes_evidence_only_validated_activity(self):
        Actividad.objects.create(autor=self.func_d1,delegacion=self.d1,item=self.item2,fecha=date(2026,2,10),solicitud='Prueba',accion='Gestión',sector='Centro',estado='Validada')
        self.client.force_login(self.admin)
        r=self.client.get(f'/api/cumplimiento/colectivo/?periodo={self.periodo.pk}')
        self.assertEqual(r.status_code,200,r.content)
        total=sum(x['actividades_ponderadas'] for x in r.json()['data']['evolucion_trimestral'])
        self.assertEqual(total,0,'PDF §13: la evolución ponderada incluye Validada sin decisión explícita de ponderación')

    def test_compliance_export_includes_generation_timestamp(self):
        from openpyxl import load_workbook
        from io import BytesIO
        self.client.force_login(self.admin)
        r=self.client.get(f'/api/cumplimiento/colectivo/?periodo={self.periodo.pk}&export=1')
        self.assertEqual(r.status_code,200,r.content)
        w=load_workbook(BytesIO(r.content),data_only=True)
        values=[str(v).casefold() for row in w.active.iter_rows(values_only=True) for v in row if v is not None]
        self.assertTrue(any('generado' in v or 'generación' in v or 'generacion' in v for v in values),'PDF §16: XLSX no informa fecha y hora de generación')

    def test_expediente_social_cierre_sin_beneficio(self):
        from .models import Atencion, TipoAtencion, SubAtencion
        tipo = TipoAtencion.objects.create(codigo='SOC2', nombre='Asistencia Social 2')
        sub = SubAtencion.objects.create(codigo='SUB2', nombre='Orientación', tipo_atencion=tipo)
        atencion = Atencion.objects.create(
            folio='CASO-SOC-02-G1', solicitante='Maria Soto', rut_solicitante='15.678.901-2',
            tipo_atencion=tipo, sub_atencion=sub, descripcion='Orientación inicial',
            delegacion=self.d1, usuario=self.func_d1, caso_social='CASO-SOC-02', numero_gestion=1,
            tipo_gestion='Cierre de caso: orientación completada sin beneficio',
            gestion_realizada='Usuario derivado a red de salud. Caso social cerrado sin entrega de beneficio.',
            fecha_visita_realizada=date(2026, 1, 15)
        )
        self.client.force_login(self.func_d1)
        r = self.client.get('/api/casos-sociales/')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        results = body.get('results') if 'results' in body else body.get('data', {}).get('results', [])
        caso = next(x for x in results if x['caso_social'] == 'CASO-SOC-02')
        self.assertEqual(caso['estado_general'], 'Cerrado')
        self.assertIn('Cierre', caso['resultado'])
        self.assertEqual(caso['fecha_cierre'], '2026-01-15')

    def make_case(self, text):
        from .models import Atencion, TipoAtencion, SubAtencion
        from .excel_api import case_summary
        t = TipoAtencion.objects.create(codigo='AUD-SOC', nombre='Prueba Social')
        sub = SubAtencion.objects.create(codigo='AUD-SUB', nombre='Orientación', tipo_atencion=t)
        a = Atencion.objects.create(
            folio='AUD-CASE', solicitante='Persona ficticia', tipo_atencion=t, sub_atencion=sub,
            descripcion='Atención en curso', delegacion=self.d1, usuario=self.func_d1,
            caso_social='AUD-CASE', numero_gestion=1, tipo_gestion='Seguimiento', gestion_realizada=text
        )
        return case_summary([a])

    def test_case_not_closed_by_negated_closure(self):
        result = self.make_case('No corresponde cierre; el caso sigue en seguimiento.')
        self.assertNotEqual(result['estado_general'], 'Cerrado', 'Una negación del cierre provoca cierre automático por palabra clave')

    def test_case_not_closed_by_pending_benefit(self):
        result = self.make_case('Usuario sigue sin beneficio; continúa en evaluación y con antecedentes pendientes.')
        self.assertNotEqual(result['estado_general'], 'Cerrado', 'Caso pendiente cerrado por mencionar sin beneficio')

    def test_evolution_respects_area_filter(self):
        from .models import Cargo, Usuario
        ca = Cargo.objects.create(codigo='AUD-A', nombre='Cargo A', area='Área A')
        cb = Cargo.objects.create(codigo='AUD-B', nombre='Cargo B', area='Área B')
        self.func_d1.cargo = ca
        self.func_d1.save()
        other = Usuario.objects.create_user('audit-other', delegacion=self.d1, rol=self.r_func, cargo=cb)
        for u in [self.func_d1, other]:
            Actividad.objects.create(autor=u, delegacion=self.d1, item=self.item2, fecha=date(2026, 2, 10), solicitud='Prueba', accion='Gestión', sector='Centro', estado='Aprobada y pondera')
        self.client.force_login(self.admin)
        r = self.client.get('/api/cumplimiento/colectivo/', {'periodo': self.periodo.pk, 'area': 'Área A'})
        self.assertEqual(r.status_code, 200, r.content)
        count = sum(x['actividades_ponderadas'] for x in r.json()['data']['evolucion_trimestral'])
        self.assertEqual(count, 1, 'La evolución incluye actividades de un área excluida por el filtro seleccionado')

    def test_compliance_export_includes_area_filter(self):
        from openpyxl import load_workbook
        from io import BytesIO
        from .models import Cargo
        ca = Cargo.objects.create(codigo='AUD-A2', nombre='Cargo A2', area='Área A')
        self.func_d1.cargo = ca
        self.func_d1.save()
        self.client.force_login(self.admin)
        r = self.client.get(f'/api/cumplimiento/colectivo/?periodo={self.periodo.pk}&area=Área+A&export=1')
        self.assertEqual(r.status_code, 200, r.content)
        w = load_workbook(BytesIO(r.content), data_only=True)
        values = [str(v) for row in w.active.iter_rows(values_only=True) for v in row if v is not None]
        self.assertIn('Área A', values, 'El reporte XLSX exportado no incluye el área filtrada')

    def test_documented_closing_case_can_be_registered_via_api(self):
        from .models import TipoAtencion, SubAtencion
        t = TipoAtencion.objects.create(codigo='AUD-SOC-CLOSE', nombre='Orientación de prueba')
        sub = SubAtencion.objects.create(codigo='AUD-SUB-CLOSE', nombre='Orientación', tipo_atencion=t)
        self.client.force_login(self.func_d1)
        r = self.client.post('/api/atenciones/', {
            'solicitante': 'Persona ficticia', 'tipo_atencion': t.pk, 'sub_atencion': sub.pk,
            'descripcion': 'Orientación inicial', 'nuevo_caso': True,
            'tipo_gestion': 'Cierre de caso: orientación completada sin beneficio',
            'gestion_realizada': 'Orientación completada; cierre administrativo sin beneficio.'
        }, content_type='application/json')
        self.assertEqual(r.status_code, 201, r.content)
        code = r.json()['data']['caso_social']
        case_resp = self.client.get(f'/api/casos-sociales/{code}/')
        self.assertEqual(case_resp.status_code, 200)
        self.assertEqual(case_resp.json()['data']['estado_general'], 'Cerrado')

    def test_explicit_case_closure_without_benefit_and_audit(self):
        from .models import TipoAtencion, SubAtencion, Atencion, EventoLocal
        t = TipoAtencion.objects.create(codigo='AUD-SOC-EXP', nombre='Caso prueba')
        sub = SubAtencion.objects.create(codigo='AUD-SUB-EXP', nombre='Subprueba', tipo_atencion=t)
        today_str = timezone.localdate().isoformat()
        a = Atencion.objects.create(
            folio='FOL-AUD-EXP-01', solicitante='Vecino Prueba', tipo_atencion=t, sub_atencion=sub,
            descripcion='Atención en curso', delegacion=self.d1, usuario=self.func_d1,
            caso_social='CS-AUD-EXP-01', numero_gestion=1, tipo_gestion='1RA GESTION'
        )
        self.client.force_login(self.func_d1)
        # Check initial state
        detail_before = self.client.get('/api/casos-sociales/CS-AUD-EXP-01/').json()['data']
        self.assertEqual(detail_before['estado_general'], 'En atención inicial')
        # Close case
        close_resp = self.client.post('/api/casos-sociales/CS-AUD-EXP-01/cerrar/', {
            'resultado': 'Cierre de caso: orientación completada sin beneficio',
            'motivo': 'Orientación administrativa completada satisfactoriamente',
            'fecha_cierre': today_str,
            '_version': 1
        }, content_type='application/json')
        self.assertEqual(close_resp.status_code, 200, close_resp.content)
        # Query case again
        detail_after = self.client.get('/api/casos-sociales/CS-AUD-EXP-01/').json()['data']
        self.assertEqual(detail_after['estado_general'], 'Cerrado')
        self.assertEqual(detail_after['fecha_cierre'], today_str)
        self.assertIn('Cierre', detail_after['resultado'])
        self.assertTrue(detail_after['cierre']['cerrado'])
        # Check audit event
        self.assertTrue(EventoLocal.objects.filter(recurso='casos-sociales', accion='cerrar_sin_beneficio', registro=a.pk).exists())
        # Check double close returns 409
        dup_resp = self.client.post('/api/casos-sociales/CS-AUD-EXP-01/cerrar/', {
            'resultado': 'Otro cierre',
            'fecha_cierre': today_str
        }, content_type='application/json')
        self.assertEqual(dup_resp.status_code, 409)

    def test_explicit_case_closure_validations(self):
        from .models import TipoAtencion, SubAtencion, Atencion, Delegacion, Usuario
        t = TipoAtencion.objects.create(codigo='AUD-SOC-VAL', nombre='Caso prueba val')
        sub = SubAtencion.objects.create(codigo='AUD-SUB-VAL', nombre='Subprueba val', tipo_atencion=t)
        today_str = timezone.localdate().isoformat()
        Atencion.objects.create(
            folio='FOL-AUD-VAL-01', solicitante='Vecino Val', tipo_atencion=t, sub_atencion=sub,
            descripcion='Atención val', delegacion=self.d1, usuario=self.func_d1,
            caso_social='CS-AUD-VAL-01', numero_gestion=1, tipo_gestion='1RA GESTION'
        )
        self.client.force_login(self.func_d1)
        # Future date rejected
        r_future = self.client.post('/api/casos-sociales/CS-AUD-VAL-01/cerrar/', {
            'resultado': 'Cierre prueba', 'fecha_cierre': '2099-01-01'
        }, content_type='application/json')
        self.assertEqual(r_future.status_code, 400)
        # Version conflict rejected
        r_ver = self.client.post('/api/casos-sociales/CS-AUD-VAL-01/cerrar/', {
            'resultado': 'Cierre prueba', 'fecha_cierre': today_str, '_version': 99
        }, content_type='application/json')
        self.assertEqual(r_ver.status_code, 409)
        # Other delegation rejected
        d_other = Delegacion.objects.create(codigo='D-OTHER', nombre='Otra Delegacion')
        u_other = Usuario.objects.create_user('user-other', delegacion=d_other, rol=self.r_func)
        self.client.force_login(u_other)
        r_auth = self.client.post('/api/casos-sociales/CS-AUD-VAL-01/cerrar/', {
            'resultado': 'Cierre prueba', 'fecha_cierre': today_str
        }, content_type='application/json')
        self.assertEqual(r_auth.status_code, 403)

    def test_closed_case_rejects_next_management_at_server(self):
        from .models import TipoAtencion, SubAtencion, Atencion
        t = TipoAtencion.objects.create(codigo='SOC-END2', nombre='Orientación de prueba 2')
        sub = SubAtencion.objects.create(codigo='SUB-END2', nombre='Orientación 2', tipo_atencion=t)
        self.client.force_login(self.func_d1)
        base = {'solicitante': 'Persona ficticia', 'tipo_atencion': t.pk, 'sub_atencion': sub.pk, 'descripcion': 'Orientación', 'gestion_realizada': 'Se entrega orientación sin informe social'}
        r = self.client.post('/api/atenciones/', dict(base, nuevo_caso=True, tipo_gestion='1RA GESTION'), content_type='application/json')
        self.assertEqual(r.status_code, 201, r.content)
        code = r.json()['data']['caso_social']
        r_close = self.client.post(f'/api/casos-sociales/{code}/cerrar/', {'_version': 1, 'resultado': 'Orientación completada', 'motivo': 'No requiere beneficio ni informe social', 'fecha_cierre': timezone.localdate().isoformat()}, content_type='application/json')
        self.assertEqual(r_close.status_code, 200, r_close.content)
        r_next = self.client.post('/api/atenciones/', dict(base, caso_social=code, tipo_gestion='2DA GESTION'), content_type='application/json')
        self.assertIn(r_next.status_code, [400, 403, 409], 'Se agrega una segunda gestión a un expediente cerrado explícitamente')

    def test_closing_without_report_preserves_missing_report_date(self):
        from .models import TipoAtencion, SubAtencion, Atencion
        t = TipoAtencion.objects.create(codigo='SOC-END3', nombre='Orientación de prueba 3')
        sub = SubAtencion.objects.create(codigo='SUB-END3', nombre='Orientación 3', tipo_atencion=t)
        self.client.force_login(self.func_d1)
        base = {'solicitante': 'Persona ficticia 3', 'tipo_atencion': t.pk, 'sub_atencion': sub.pk, 'descripcion': 'Orientación 3', 'gestion_realizada': 'Se entrega orientación sin informe social'}
        r = self.client.post('/api/atenciones/', dict(base, nuevo_caso=True, tipo_gestion='1RA GESTION'), content_type='application/json')
        self.assertEqual(r.status_code, 201, r.content)
        code = r.json()['data']['caso_social']
        pk = r.json()['data']['id']
        r_close = self.client.post(f'/api/casos-sociales/{code}/cerrar/', {'_version': 1, 'resultado': 'Orientación completada', 'motivo': 'No requiere beneficio ni informe social', 'fecha_cierre': timezone.localdate().isoformat()}, content_type='application/json')
        self.assertEqual(r_close.status_code, 200, r_close.content)
        a = Atencion.objects.get(pk=pk)
        self.assertIsNone(a.fecha_entrega_informe, 'Cerrar sin emitir informe fabrica una fecha de entrega de informe')

    def test_coordinacion_activity_approved_and_ponders_included(self):
        import uuid
        from decimal import Decimal
        from .models import ReglaActividad, PeriodoGestion, AsignacionMeta
        from .performance import reasons
        from .absences import summary
        
        # 1. Configuración de período activo (hoy), calendario, asignación aprobada y regla oficial como Coordinación
        p_active = PeriodoGestion.objects.create(
            codigo='PER-2026-Q4-COORD', nombre='2026-Q4-COORD', anio=2026, numero=4,
            fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31),
            estado=True, cerrado=False
        )
        from .models import CalendarioFuncionario
        CalendarioFuncionario.objects.create(
            delegacion=self.d1, funcionario=self.func_d1, periodo=p_active,
            semana=['Completa', 'Completa', 'Completa', 'Completa', 'Completa', 'No laboral', 'No laboral'],
            no_laborables=[], version=1, autor=self.admin
        )
        asig = AsignacionMeta.objects.create(
            funcionario=self.func_d1, periodo=p_active, item=self.item2,
            delegacion=self.d1, cantidad_objetivo=Decimal('10.00'),
            ponderacion=Decimal('100.00'), estado=True, autor=self.admin,
            snapshot={'plan_aprobado': True, 'ponderacion_total': '100.00'},
            version=1
        )
        ReglaActividad.objects.update_or_create(
            delegacion=self.d1, item=self.item2,
            defaults={'version': 1, 'autor': self.admin, 'clasificacion': 'Coordinación', 'valida_para_puntuar': False, 'motivo': 'Coordinación territorial'}
        )
        
        # 2. Registro normal de actividad por funcionario en la fecha de hoy (flujo real dentro de plazo)
        self.client.force_login(self.func_d1)
        r_cap = self.client.post('/api/captura/', {
            'clave_idempotencia': uuid.uuid4().hex,
            'actividad': {
                'item': self.item2.pk,
                'asignacion_meta': asig.pk,
                'fecha': timezone.localdate().isoformat(),
                'solicitud': 'Mesa intersectorial',
                'accion': 'Coordinación de operativos',
                'contacto': 'Vecino Juan',
                'telefono': '912345678',
                'sector': 'Centro'
            }
        }, content_type='application/json')
        self.assertEqual(r_cap.status_code, 201, r_cap.content)
        act_id = r_cap.json()['data']['id']
        act = Actividad.objects.get(pk=act_id)
        
        # Verificar que el registro preliminar clasificó como no puntuable
        self.assertEqual(act.elegibilidad_snapshot['clasificacion'], 'Coordinación')
        self.assertFalse(act.elegibilidad_snapshot['potencialmente_puntuable'])
        self.assertIn('Las gestiones de coordinación no generan puntaje.', act.elegibilidad_snapshot['motivos'])
        
        # Verificar semáforo previo a revisión: excluida
        motivos_previos = reasons(act, list(act.evidencias.all()))
        self.assertIn('Las gestiones de coordinación no generan puntaje.', motivos_previos)
        self.assertIn('La actividad está pendiente de verificación.', motivos_previos)
        
        # 3. Verificador revisa con dictamen explícito "Aprobada y pondera"
        self.client.force_login(self.revisor_d1)
        r_rev = self.client.post(f'/api/operacion/actividades/{act.pk}/revisar/', {
            '_version': act.version,
            'decision': 'Aprobada y pondera',
            'observacion': 'Acreditada gestión de coordinación sustantiva con acta'
        }, content_type='application/json')
        self.assertEqual(r_rev.status_code, 200, r_rev.content)
        act.refresh_from_db()
        self.assertEqual(act.estado, 'Aprobada y pondera')
        
        # 4. Semáforo posterior: decisión del verificador prevalece y la actividad pondera
        motivos_post = reasons(act, list(act.evidencias.all()))
        self.assertEqual(motivos_post, [], f"Actividad aprobada que pondera tiene exclusiones: {motivos_post}")
        
        s = summary(self.d1, self.func_d1, p_active)
        meta_item = next(m for m in s['metas'] if m['item'] == self.item2.pk)
        self.assertEqual(meta_item['validas'], 1)
        self.assertEqual(meta_item['unidades_reconocidas'], '1.00')

    def test_recovery_by_username_accepted(self):
        self.client.logout()
        r = self.client.post('/api/recuperacion/', {'username': self.func_d1.username}, content_type='application/json')
        self.assertEqual(r.status_code, 200)

    def test_upcoming_milestones_date_and_area_filters(self):
        from .milestone_models import Hito
        from .models import PeriodoGestion
        
        # Período activo (vigente a la fecha de hoy, Q4 2026)
        p_active = PeriodoGestion.objects.create(
            codigo='PER-2026-Q4-QA', nombre='2026-Q4-QA', anio=2026, numero=4,
            fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31),
            estado=True, cerrado=False
        )
        # Hito en fecha pasada dentro del trimestre activo
        Hito.objects.create(
            delegacion=self.d1, nombre='Hito Pasado Histórico', descripcion='Desc',
            fecha_inicio=date(2026, 10, 15), territorio='Centro', autor=self.func_d1
        )
        # Hito en fecha futura dentro del trimestre activo
        Hito.objects.create(
            delegacion=self.d1, nombre='Hito Próximo Vigente', descripcion='Desc',
            fecha_inicio=timezone.localdate() + timedelta(days=2), territorio='Centro', autor=self.func_d1
        )
        self.client.force_login(self.admin)
        
        # 1. Consulta en período activo: sólo incluye hitos futuros vigentes
        r_active = self.client.get(f'/api/cumplimiento/colectivo/?periodo={p_active.pk}')
        self.assertEqual(r_active.status_code, 200)
        data_active = r_active.json()['data']
        self.assertFalse(data_active['hitos_historicos'])
        self.assertFalse(any(h['nombre'] == 'Hito Pasado Histórico' for h in data_active['hitos_proximos']))
        self.assertTrue(any(h['nombre'] == 'Hito Próximo Vigente' for h in data_active['hitos_proximos']))
        
        # 2. Consulta en período pasado o cerrado (self.periodo es 2026-Q1, finalizado en marzo):
        # Aclara formalmente vista histórica y no lo presenta como "próximo"
        r_past = self.client.get(f'/api/cumplimiento/colectivo/?periodo={self.periodo.pk}')
        self.assertEqual(r_past.status_code, 200)
        data_past = r_past.json()['data']
        self.assertTrue(data_past['hitos_historicos'])
        self.assertIn('Vista histórica', data_past['hitos_nota'])

    def test_rol_catalog_code(self):
        from .local_api import serialize, RESOURCES
        data = serialize(self.r_func, RESOURCES['roles'][1])
        self.assertIn('codigo', data)
        self.assertTrue(data['codigo'].startswith('ROL-'))

    def test_resilience_and_acceptance_evidence_present(self):
        import json
        from pathlib import Path
        p_bench = Path('docs/evidencias/2026-11-28/rendimiento/export_benchmark_20261128.json')
        p_rest = Path('docs/evidencias/2026-11-28/rendimiento/restore_resultado_20261128.json')
        p_acta = Path('docs/evidencias/2026-11-28/ACTA_ACEPTACION_DELIMITACIONES_OPERATIVAS.md')
        self.assertTrue(p_bench.exists(), 'Falta archivo de evidencia de benchmark de exportación')
        self.assertTrue(p_rest.exists(), 'Falta archivo de evidencia de ensayo de restauración')
        self.assertTrue(p_acta.exists(), 'Falta acta de aceptación expresa de delimitaciones operativas')
        
        bench_data = json.loads(p_bench.read_text())
        if 'resumen' in bench_data:
            for b in bench_data['resumen']:
                self.assertTrue(b['cumple_sla_sincrono'])
                self.assertEqual(b['solicitudes_exitosas'], b['concurrencia'])
        else:
            self.assertEqual(bench_data['estado_http'], 200)
            self.assertTrue(bench_data['cumple_sla_sincrono'])
        
        rest_data = json.loads(p_rest.read_text())
        if 'integridad_base_datos' in rest_data:
            self.assertTrue(rest_data['integridad_base_datos']['coincidencia_exacta_tablas_y_filas'])
            self.assertEqual(rest_data['delimitacion_rpo_operativo']['rpo_ensayo_sincrono_transacciones_perdidas'], 0)
        else:
            self.assertTrue(rest_data['integridad_exacta_conteos'])
            self.assertEqual(rest_data['perdida_transacciones_rpo'], 0)




