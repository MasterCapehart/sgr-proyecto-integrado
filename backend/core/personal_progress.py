"""Resumen personal de lectura; no calcula metas ni altera permisos existentes."""
import calendar
import re
from datetime import date, datetime, time, timedelta
from django.db.models import Count, Q
from django.utils import timezone
from django.views.decorators.http import require_GET
from . import local_api as api, domain_api as domain
from .models import Atencion


def bounds(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def task(kind, obj, title, url, priority, due=None):
    return dict(kind=kind, id=obj.pk, title=title, url=url, priority=priority,
                due=due.isoformat() if due else None)


@require_GET
def overview(request):
    user = request.user
    if not user.is_authenticated or not user.is_active:
        return api.error('Inicia sesión.', 401)
    if not user.is_superuser and (not user.rol_id or not user.rol.estado):
        return api.error('Tu rol no está habilitado.', 403)
    delegation = api.active_delegation(request)
    if delegation is None:
        return api.error('Selecciona una delegación autorizada.', 403)
    today = timezone.localdate()
    trimestre_id = request.GET.get('trimestre') or request.GET.get('periodo')
    period_param = request.GET.get('mes')
    from .models import PeriodoGestion
    active_period = None
    if trimestre_id:
        if str(trimestre_id).isdigit():
            active_period = PeriodoGestion.objects.filter(pk=int(trimestre_id)).first()
        else:
            active_period = PeriodoGestion.objects.filter(Q(codigo=trimestre_id)|Q(nombre=trimestre_id)).first()
        if not active_period:
            return api.error('Trimestre o período no encontrado.', 404)

    if active_period:
        start = active_period.fecha_inicio
        end = active_period.fecha_fin + timedelta(days=1)
        days = (active_period.fecha_fin - active_period.fecha_inicio).days + 1
        period_label = active_period.nombre
    else:
        period = period_param or today.strftime('%Y-%m')
        if not re.fullmatch(r'\d{4}-\d{2}', str(period)):
            return api.error('Selecciona un mes válido con formato AAAA-MM.', 400)
        try:
            year, month = map(int, period.split('-'))
            start = date(year, month, 1)
            if not 2000 <= year <= 2100 or start > today:
                raise ValueError
            days = calendar.monthrange(year, month)[1]
            end = start + timedelta(days=days)
            period_label = period
        except ValueError:
            return api.error('Selecciona un mes válido que no sea futuro.', 400)

    def allowed(resource, action='ver'):
        return api.allowed(user, resource, action)

    activities = domain.scoped(request, 'actividades').filter(autor=user) if allowed('actividades') else None
    commitments = domain.scoped(request, 'compromisos').filter(responsable=user) if allowed('compromisos') else None
    evidence = domain.scoped(request, 'evidencias').filter(actividad__autor=user, siguiente_version__isnull=True).exclude(estado='Anulada') if allowed('evidencias') else None
    attentions = Atencion.objects.filter(Q(delegacion=delegation) | Q(delegacion_responsable=delegation), usuario=user, estado=True) if allowed('atenciones') else None

    def monthly(qs, field='creado'):
        return qs.filter(**{field+'__gte': bounds(start), field+'__lt': bounds(end)})

    d_start = start.strftime('%Y-%m-%d')
    d_end = (end - timedelta(days=1)).strftime('%Y-%m-%d')
    p_code = active_period.codigo if active_period else ''
    p_param = f'&periodo={p_code}' if p_code else ''
    month_data = dict(
        attentions=None, attentions_url=f'pages/ingreso-atencion.html?desde={d_start}&hasta={d_end}&delegacion={delegation.pk}',
        activities=None, activities_url=f'pages/desempeno.html?desde={d_start}&hasta={d_end}&autor={user.pk}&delegacion={delegation.pk}{p_param}',
        commitments=None, commitments_url=f'pages/tubo-trabajo.html?desde={d_start}&hasta={d_end}&responsable={user.pk}&delegacion={delegation.pk}',
        evidence=None, evidence_url=f'pages/evidencias.html?desde={d_start}&hasta={d_end}&autor={user.pk}&delegacion={delegation.pk}{p_param}'
    )
    if attentions is not None:
        month_data['attentions'] = monthly(attentions, 'fecha_registro').count()
    if activities is not None:
        month_data['activities'] = activities.filter(fecha__gte=start, fecha__lte=end - timedelta(days=1)).count()
    if commitments is not None:
        c_qs = commitments.filter(fecha_comprometida__gte=start, fecha_comprometida__lte=end - timedelta(days=1))
        v = c_qs.aggregate(total=Count('pk'), closed=Count('pk', filter=Q(estado__in=['Realizado','Cerrado'])))
        month_data['commitments'] = dict(v, percent=round(v['closed'] * 100 / v['total']) if v['total'] else None)
    if evidence is not None:
        month_data['evidence'] = monthly(evidence).aggregate(
            approved=Count('pk', filter=Q(estado='Aprobada')),
            waiting=Count('pk', filter=Q(estado='Pendiente')),
            correction=Count('pk', filter=Q(estado__in=['Corrección', 'Rechazada'])))

    weeks = []
    for day in range(1, days+1, 7):
        a, b = start + timedelta(days=day-1), start + timedelta(days=min(day+6, days))
        def count(qs, field):
            return qs.filter(**{field+'__gte': bounds(a), field+'__lt': bounds(b)}).count() if qs is not None else None
        def count_dates(qs, field):
            return qs.filter(**{field+'__gte': a, field+'__lte': min(b, end - timedelta(days=1))}).count() if qs is not None else None
        weeks.append(dict(label=f'{day}–{min(day+6, days)}',
                          attentions=count(attentions, 'fecha_registro'), activities=count_dates(activities, 'fecha')))

    pending = dict(commitments=None, overdue=None, correction=None, review=None, drafts=None, waiting=None, activity_correction=None)
    tasks = []
    if commitments is not None:
        opened = commitments.exclude(estado__in=['Realizado', 'Cerrado', 'No aplica'])
        pending['commitments'] = opened.count()
        pending['overdue'] = opened.filter(fecha_comprometida__lt=today).count()
        for obj in opened.order_by('fecha_comprometida', 'pk')[:5]:
            priority = 'overdue' if obj.fecha_comprometida < today else 'soon' if obj.fecha_comprometida <= today+timedelta(days=7) else 'normal'
            tasks.append(task('commitment', obj, obj.descripcion, f'pages/compromiso-detalle.html?id={obj.pk}', priority, obj.fecha_comprometida))
    corrective = None
    if evidence is not None:
        pending['waiting'] = evidence.filter(estado='Pendiente').count()
        if allowed('actividades', 'editar'):
            corrective = evidence.filter(estado__in=['Corrección', 'Rechazada'])
            pending['correction'] = corrective.count()
            for obj in corrective.only('id', 'nombre_archivo')[:5]:
                tasks.append(task('correction', obj, obj.nombre_archivo, f'pages/evidencias.html?registro={obj.pk}', 'action'))
    if activities is not None and allowed('actividades', 'editar'):
        drafts = activities.filter(estado='Borrador')
        pending['drafts'] = drafts.count()
        for obj in drafts.only('id', 'solicitud')[:3]:
            tasks.append(task('draft', obj, obj.solicitud, f'pages/desempeno.html?registro={obj.pk}', 'normal'))
        corrections = activities.filter(estado__in=['Corrección', 'Rechazada', 'Solicitud de antecedentes'])
        if corrective is not None:
            corrections = corrections.exclude(pk__in=corrective.values('actividad_id'))
        pending['activity_correction'] = corrections.count()
        for obj in corrections.only('id', 'solicitud')[:3]:
            tasks.append(task('activity_correction', obj, obj.solicitud, f'pages/desempeno.html?registro={obj.pk}', 'action'))
    if allowed('evidencias') and allowed('evidencias', 'revisar'):
        reviews = domain.scoped(request, 'evidencias').filter(estado='Pendiente', siguiente_version__isnull=True).exclude(Q(autor=user) | Q(actividad__autor=user))
        pending['review'] = reviews.count()
        for obj in reviews.order_by('creado', 'pk').only('id', 'nombre_archivo')[:5]:
            tasks.append(task('review', obj, obj.nombre_archivo, f'pages/validacion.html?registro={obj.pk}', 'action'))
    ranking = {'overdue': 0, 'action': 1, 'soon': 2, 'normal': 3}
    tasks.sort(key=lambda t: (ranking[t['priority']], t['due'] or '', t['id']))

    # Indicadores mínimos de dashboard personal (RC13)
    last_act = activities.order_by('-fecha', '-id').first() if activities is not None else None
    ultimo_registro = dict(id=last_act.pk, fecha=last_act.fecha.isoformat(), solicitud=last_act.solicitud) if last_act else None
    act_count = month_data.get('activities') or 0
    elapsed_days = min(days, max(1, (today - start).days + 1)) if today >= start else 0
    promedio_diario = round(act_count / elapsed_days, 2) if elapsed_days > 0 else 0

    from .matrix_models import Reclamo
    from .milestone_models import Hito
    rec_qs = Reclamo.objects.filter(delegacion=delegation, fecha__gte=start, fecha__lte=end - timedelta(days=1))
    if not api.allowed(user, 'reclamos', 'ver_equipo'):
        rec_qs = rec_qs.filter(Q(autor=user)|Q(profesional=user))
    reclamos_count = rec_qs.filter(clase='Reclamo').count()
    felicitaciones_count = rec_qs.filter(clase='Felicitación').count()

    today_date = timezone.localdate()
    period_end = end - timedelta(days=1)
    is_past = today_date > period_end
    if is_past:
        hitos_base = Hito.objects.filter(delegacion=delegation, activo=True, fecha_inicio__gte=start, fecha_inicio__lte=period_end)
        hitos_historicos = True
        hitos_nota = 'Vista histórica: hitos registrados en el período concluido.'
    else:
        min_date = max(today_date, start)
        hitos_base = Hito.objects.filter(delegacion=delegation, activo=True, fecha_inicio__gte=min_date, fecha_inicio__lte=period_end).exclude(estado__in=['Finalizado', 'Cancelado'])
        hitos_historicos = False
        hitos_nota = 'Próximos hitos vigentes.'
    if not api.allowed(user, 'hitos', 'ver_equipo'):
        hitos_base = hitos_base.filter(responsables=user)
    hitos_proximos = [{'id': h.pk, 'nombre': h.nombre, 'fecha_inicio': h.fecha_inicio.isoformat() if h.fecha_inicio else None, 'estado': h.estado} for h in hitos_base.order_by('fecha_inicio', 'id')[:5]]

    response = api.ok(dict(period=period_label,
                           periodos=list(PeriodoGestion.objects.filter(estado=True).order_by('-fecha_inicio').values('id', 'nombre', 'cerrado')),
                           generated_at=timezone.now().isoformat(),
                           delegation=delegation.nombre, month=month_data, weeks=weeks,
                           pending=pending, tasks=tasks[:12],
                           ultimo_registro=ultimo_registro,
                           promedio_diario=promedio_diario,
                           reclamos_felicitaciones=dict(reclamos=reclamos_count, felicitaciones=felicitaciones_count),
                           hitos_proximos=hitos_proximos,
                           hitos_historicos=hitos_historicos,
                           hitos_nota=hitos_nota,
                           scope='Solo tus registros en la delegación activa. Pendientes de todo el historial; avance del período seleccionado.'))
    response['Cache-Control'] = 'private, no-store'
    return response
