"""Regresiones de la carga: contexto, conservación e integridad transaccional."""
import io
import os
from datetime import date
from unittest.mock import patch

from django.core.management import call_command, CommandError
from django.test import TestCase

from core.models import Delegacion, Rol, PeriodoGestion, Usuario, ItemMeta
from core.domain_models import Actividad, Compromiso
from core.management.commands.cargar_datos_demo_eva3 import Command


class DemoEva3Tests(TestCase):
    def setUp(self):
        self.d = Delegacion.objects.create(codigo='D01', nombre='Demostración')
        self.period = PeriodoGestion.objects.create(
            codigo='EVA-Q4', nombre='Octubre diciembre', anio=2026, numero=4,
            fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31))
        for name in ['Administrador', 'Delegado', 'Coordinador', 'Funcionario', 'Verificador', 'Consulta']:
            Rol.objects.create(nombre=name, permisos=[])
        self.env = patch.dict(os.environ, {'SGR_DEMO_PASSWORD': 'Prueba-Aislada!49x'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def load(self):
        call_command('cargar_datos_demo_eva3', stdout=io.StringIO())

    def test_resolves_period_by_dates_not_database_id(self):
        self.assertNotEqual(self.period.pk, 3)
        self.load()
        self.assertTrue(Actividad.objects.filter(codigo='DEMO-EVA3-ACT-A-01').exists())

    def test_rerun_preserves_ids_password_and_unrelated_activity(self):
        self.load()
        user = Usuario.objects.get(username='demo_eva3_a')
        user.set_password('Personal-Clave!93x')
        user.save()
        activity = Actividad.objects.get(codigo='DEMO-EVA3-ACT-A-01')
        other = Actividad.objects.create(
            autor=user, delegacion=self.d, item=activity.item, fecha=date(2026, 9, 1),
            codigo='AJENA-DEMO', solicitud='No borrar', accion='Trabajo anterior', sector='Ceres')
        self.load()
        self.assertEqual(Actividad.objects.get(codigo=activity.codigo).pk, activity.pk)
        self.assertTrue(Actividad.objects.filter(pk=other.pk).exists())
        user.refresh_from_db()
        self.assertTrue(user.check_password('Personal-Clave!93x'))

    def test_missing_role_fails_before_creating_data(self):
        Rol.objects.filter(nombre='Verificador').delete()
        with self.assertRaises(CommandError):
            self.load()
        self.assertFalse(Usuario.objects.exists())

    def test_failure_rolls_back_entire_load(self):
        def fail(command, *args, **kwargs):
            ItemMeta.objects.create(codigo='ROLLBACK', nombre='Debe revertirse')
            raise RuntimeError('Fallo intermedio')
        with patch.object(Command, '_load_data', fail, create=True):
            with self.assertRaises(RuntimeError):
                self.load()
        self.assertFalse(ItemMeta.objects.filter(codigo='ROLLBACK').exists())

    def test_context_collision_does_not_delete_other_delegation(self):
        self.load()
        activity = Actividad.objects.get(codigo='DEMO-EVA3-ACT-A-01')
        d2 = Delegacion.objects.create(codigo='D02', nombre='Otra')
        Compromiso.objects.filter(folio='DEMO-EVA3-T01').update(delegacion=d2)
        with self.assertRaises(CommandError):
            self.load()
        self.assertTrue(Compromiso.objects.filter(folio='DEMO-EVA3-T01', delegacion=d2).exists())
        self.assertEqual(Actividad.objects.get(pk=activity.pk).delegacion_id, self.d.pk)

    def test_closed_period_does_not_change_data(self):
        self.period.cerrado = True
        self.period.save()
        with self.assertRaises(CommandError):
            self.load()
        self.assertFalse(Usuario.objects.exists())

    def test_loaded_activities_can_be_listed_and_choices_are_valid(self):
        from core.domain_api import representation
        from core.matrix_models import Reclamo
        self.load()
        for activity in Actividad.objects.filter(codigo__startswith='DEMO-EVA3-'):
            self.assertIn('clasificacion', representation(activity))
        for obj in Reclamo.objects.all():
            field = obj._meta.get_field('procedencia')
            self.assertIn(obj.procedencia, dict(field.choices))

    def test_absence_overlap_and_half_day_count_once(self):
        from core.absences import summary
        from core.absence_models import AusenciaFuncionario, CalendarioFuncionario
        self.load()
        user = Usuario.objects.get(username='demo_eva3_d')
        cal = CalendarioFuncionario.objects.get(funcionario=user, periodo=self.period)
        for start, end, jornada in [(date(2026, 11, 2), date(2026, 11, 3), 'Completa'),
                                    (date(2026, 11, 23), date(2026, 11, 23), 'Mañana')]:
            AusenciaFuncionario.objects.create(calendario=cal, delegacion=self.d, autor=user,
                tipo='Otra ausencia justificada', inicio=start, fin=end, jornada=jornada,
                justificacion='Caso aislado; se revierte al terminar la prueba')
        result = summary(self.d, user, self.period)
        self.assertEqual(result['dias_ausencia'], '15.50')
        self.assertEqual(result['dias_disponibles'], '50.50')

    def test_calculations_match_full_precision_and_no_duplicate_rows(self):
        from core.absences import summary
        from core.collective import consolidate
        self.load()
        results = []
        for suffix, expected in [('a', '120.00'), ('b', '60.00'), ('c', '20.00'), ('d', '103.53')]:
            user = Usuario.objects.get(username='demo_eva3_' + suffix)
            result = summary(self.d, user, self.period)
            self.assertEqual(result['metas'][0]['cumplimiento'], expected)
            results.append(result)
        self.assertEqual(results[0]['metas'][0]['exceso_tope'], '1.00')
        self.assertEqual(results[3]['dias_ausencia'], '15.00')
        self.assertEqual(results[3]['metas'][0]['meta_ajustada'], '7.73')
        self.assertEqual(consolidate(results)['cumplimiento'], '74.22')
        counts = (Actividad.objects.count(), Compromiso.objects.count())
        self.load()
        self.assertEqual((Actividad.objects.count(), Compromiso.objects.count()), counts)

    def test_seeded_evidence_workflow_uses_api_and_preserves_replacement_history(self):
        import tempfile
        from django.test import override_settings
        from django.core.files.uploadedfile import SimpleUploadedFile
        from core.models import Evidencia, RevisionEvidencia, RevisionActividad
        self.load()
        author = Usuario.objects.get(username='funcionario1.qa')
        reviewer = Usuario.objects.get(username='verificador.qa')
        for user, permissions in [
            (author, ['actividades.ver', 'actividades.editar', 'evidencias.ver', 'evidencias.crear']),
            (reviewer, ['actividades.ver', 'actividades.ver_equipo', 'evidencias.ver', 'evidencias.ver_equipo', 'evidencias.revisar']),
        ]:
            role = user.rol
            role.permisos = permissions
            role.save()
        activity = Actividad.objects.get(codigo='DEMO-EVA3-FLUJO-CORREGIR')
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            self.client.force_login(author)
            def upload(previous=None):
                data = dict(actividad=activity.pk, descripcion='DEMO-EVA3: documento ficticio',
                            archivo=SimpleUploadedFile('demo.pdf', b'%PDF-1.4\n%%EOF', content_type='application/pdf'))
                if previous:
                    data['reemplaza'] = previous
                response = self.client.post('/api/operacion/evidencias/', data)
                self.assertEqual(response.status_code, 201, response.content)
                return response.json()['data']
            evidence = upload()
            # El autor no puede aprobar su propio archivo.
            response = self.client.post(f"/api/operacion/evidencias/{evidence['id']}/revisar/",
                {'_version': evidence['version'], 'decision': 'Aprobada', 'observacion': 'No permitido'}, content_type='application/json')
            self.assertEqual(response.status_code, 403)
            self.client.force_login(reviewer)
            response = self.client.post(f"/api/operacion/evidencias/{evidence['id']}/revisar/",
                {'_version': evidence['version'], 'decision': 'Corrección', 'observacion': 'Completar documento ficticio'}, content_type='application/json')
            self.assertEqual(response.status_code, 200, response.content)
            self.client.force_login(author)
            replacement = upload(evidence['id'])
            self.client.force_login(reviewer)
            response = self.client.post(f"/api/operacion/evidencias/{replacement['id']}/revisar/",
                {'_version': replacement['version'], 'decision': 'Aprobada', 'observacion': 'Respaldo ficticio corregido'}, content_type='application/json')
            self.assertEqual(response.status_code, 200, response.content)
            activity.refresh_from_db()
            response = self.client.post(f'/api/operacion/actividades/{activity.pk}/revisar/',
                {'_version': activity.version, 'decision': 'Aprobada y pondera', 'observacion': 'Decisión explícita de demostración'}, content_type='application/json')
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(RevisionEvidencia.objects.filter(evidencia__actividad=activity).count(), 2)
            self.assertTrue(RevisionActividad.objects.filter(actividad=activity).exists())
            self.assertEqual(Evidencia.objects.get(pk=evidence['id']).siguiente_version.pk, replacement['id'])
            activity_pk = activity.pk
            self.load()
            activity.refresh_from_db()
            self.assertEqual(activity.pk, activity_pk)
            self.assertEqual(activity.estado, 'Aprobada y pondera')
            self.assertEqual(Evidencia.objects.filter(actividad=activity).count(), 2)
