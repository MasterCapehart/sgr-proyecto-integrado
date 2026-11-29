"""Comprueba la carga sin escribir datos ni declarar un ensayo de navegador."""
import json
from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from core.models import Delegacion, PeriodoGestion, Usuario
from core.domain_models import Actividad, Compromiso
from core.absences import summary
from core.collective import consolidate


class Command(BaseCommand):
    help = 'Verifica cálculos y conteos DEMO-EVA3 en la base actual (solo lectura).'

    def add_arguments(self, parser):
        parser.add_argument('--delegacion', default='D01')

    def handle(self, *args, **options):
        try:
            d = Delegacion.objects.get(codigo=options['delegacion'])
            p = PeriodoGestion.objects.get(fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31))
        except (Delegacion.DoesNotExist, PeriodoGestion.DoesNotExist) as exc:
            raise CommandError('No existe el contexto requerido.') from exc
        rows, summaries = [], []
        def check(name, expected, actual):
            rows.append(dict(caso=name, esperado=expected, obtenido=actual, aprobado=expected == actual))
        for suffix, count, valid, percent in [('a', 13, 13, '120.00'), ('b', 8, 6, '60.00'), ('c', 2, 2, '20.00'), ('d', 8, 8, '103.53')]:
            user = Usuario.objects.get(username='demo_eva3_' + suffix, delegacion=d)
            result = summary(d, user, p)
            meta = next((m for m in result['metas'] if m['codigo'] == 'DEMO-EVA3-ITEM'), {})
            for field, expected in [('total_registrado', count), ('validas', valid), ('cumplimiento', percent)]:
                check(suffix + ': ' + field, expected, meta.get(field))
            check(suffix + ': días previstos', '66.00', result['dias_previstos'])
            if suffix == 'a':
                check('A: exceso conservado', '1.00', meta.get('exceso_tope'))
            if suffix == 'd':
                check('D: ausencia', '15.00', result['dias_ausencia'])
                check('D: meta ajustada exacta', str(Decimal(10)*Decimal(51)/Decimal(66)), meta.get('meta_ajustada_exacta'))
            summaries.append(result)
        check('Índice de los cuatro casos', '74.22', consolidate(summaries)['cumplimiento'])
        control = Usuario.objects.get(username='demo_eva3_sin_eval', delegacion=d)
        check('Control sin evaluación', 0, consolidate([summary(d, control, p)])['evaluados'])
        commitments = Compromiso.objects.filter(delegacion=d, folio__in=[f'DEMO-EVA3-T{i:02d}' for i in range(1, 7)])
        check('Seis compromisos conservados', 6, commitments.count())
        today = timezone.localdate()
        open_rows = commitments.exclude(estado__in=['Realizado', 'Cerrado', 'No aplica'])
        # Los contadores dependen de la fecha real, no de un 2/1 permanente.
        deadlines = [date(2026, 11, 26), date(2026, 11, 28), date(2026, 12, 2), date(2026, 12, 15)]
        check('Vencidos a la fecha', sum(day < today for day in deadlines), open_rows.filter(fecha_comprometida__lt=today).count())
        check('Próximos a la fecha', sum(today <= day <= today + timedelta(days=7) for day in deadlines), open_rows.filter(fecha_comprometida__range=[today, today+timedelta(days=7)]).count())
        workflows = Actividad.objects.filter(delegacion=d, codigo__startswith='DEMO-EVA3-FLUJO-')
        check('Casos para flujo de respaldos', 3, workflows.count())
        check('Respaldo obligatorio en casos de flujo', True, all(a.item.requiere_evidencia for a in workflows))
        output = dict(fecha=timezone.now().isoformat(), delegacion=d.codigo, periodo=p.pk,
                      metodo='Solo lectura de modelos y motor de cálculo; no sustituye login ni ensayo por navegador.',
                      aprobados=sum(r['aprobado'] for r in rows), total=len(rows), casos=rows)
        self.stdout.write(json.dumps(output, ensure_ascii=False, indent=2))
        if not all(r['aprobado'] for r in rows):
            raise CommandError('Hay discrepancias; revise los resultados antes de presentar.')
