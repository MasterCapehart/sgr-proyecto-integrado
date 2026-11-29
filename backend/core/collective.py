"""Consolidación de resultados individuales; nunca compensa aportes sobre el tope."""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from . import absence_api as access, absences, local_api as api
from .models import Actividad

D=Decimal

def metric(rows):
    """Normaliza pesos de ítems compatibles; no mezcla unidades entre ítems."""
    usable=[r for r in rows if r.get('cumplimiento_exacto') is not None]
    if not usable or any(r.get('peso') is None for r in usable):return None,None
    weights=sum((D(r['peso']) for r in usable),D(0))
    if weights<=0:return None,None
    value=sum((D(r['cumplimiento_exacto'])*D(r['peso']) for r in usable),D(0))/weights
    objectives=[r for r in usable if r.get('objetivo_exacto') is not None]
    goal=sum((D(r['objetivo_exacto'])*D(r['peso']) for r in objectives),D(0))/weights if len(objectives)==len(usable) else None
    return value,goal

def status(value,goal):
    if value is None or goal is None:return 'Sin evaluación'
    return 'Verde' if value>=goal else 'Naranjo' if value>=goal*D('.7') else 'Rojo'

def consolidate(summaries):
    grouped={};persons=[]
    for summary in summaries:
        individual=[]
        for row in summary.get('metas',[]):
            valid=row.get('cumplimiento_exacto') is not None and row.get('meta_ajustada_exacta') is not None
            item_key=row.get('item') or row.get('id')
            group=grouped.setdefault(item_key,dict(id=item_key,codigo=row.get('codigo',''),nombre=row.get('nombre','Ítem histórico'),unidad=row.get('unidad',''),meta=D(0),reconocido=D(0),validas=0,registradas=0,exceso=D(0),evaluados=0,sin_evaluacion=0,pesos=set(),pesos_list=[],objetivo_numerador=D(0),objetivos_completos=True))
            if not valid:group['sin_evaluacion']+=1;continue
            target=D(row['meta_ajustada_exacta']);recognized=D(row['unidades_reconocidas_exactas']);weight=D(row['ponderacion'])
            group['meta']+=target;group['reconocido']+=recognized;group['validas']+=row['validas'];group['registradas']+=row['total_registrado'];group['exceso']+=D(row['validas'])-recognized;group['evaluados']+=1;group['pesos'].add(weight);group['pesos_list'].append(weight)
            objective=summary.get('objetivo_al_dia')
            if objective is None:group['objetivos_completos']=False
            else:group['objetivo_numerador']+=target*D(objective)
            individual.append(dict(cumplimiento_exacto=row['cumplimiento_exacto'],peso=str(weight) if 0<=weight<=100 else None,objetivo_exacto=objective))
        value,goal=metric(individual)
        persons.append(dict(id=summary['funcionario'],nombre=summary['funcionario_nombre'],area=summary.get('area',''),cumplimiento=absences.number(value) if value is not None else None,cumplimiento_exacto=str(value) if value is not None else None,semaforo=status(value,goal),items_evaluados=len(individual),items_sin_evaluacion=len(summary.get('metas',[]))-len(individual)))
    items=[]
    for g in grouped.values():
        value=g['reconocido']/g['meta']*100 if g['meta']>0 else None
        goal=g['objetivo_numerador']/g['meta'] if g['meta']>0 and g['objetivos_completos'] else None
        weights=g.pop('pesos');g.pop('pesos_list',None);weight=next(iter(weights)) if len(weights)==1 else None
        if weight is not None and not 0<=weight<=100:weight=None
        g.pop('objetivo_numerador');g.pop('objetivos_completos')
        for k in ['meta','reconocido','exceso']:g[k]=absences.number(g[k]) if g['evaluados'] else None
        g.update(cumplimiento=absences.number(value) if value is not None else None,cumplimiento_exacto=str(value) if value is not None else None,peso=str(weight) if weight is not None else None,objetivo_exacto=str(goal) if goal is not None else None,semaforo=status(value,goal))
        items.append(g)
    items.sort(key=lambda r:r['codigo']);persons.sort(key=lambda r:r['nombre'].casefold())
    value,goal=metric(items)
    if value is None:
        eval_persons=[p for p in persons if p.get('cumplimiento_exacto') is not None]
        if eval_persons:
            value=sum((D(p['cumplimiento_exacto']) for p in eval_persons),D(0))/len(eval_persons)
            goals=[D(s.get('objetivo_al_dia')) for s in summaries if s.get('objetivo_al_dia') is not None]
            goal=sum(goals,D(0))/len(goals) if len(goals)==len(eval_persons) else None
    return dict(items=items,personas=persons,cumplimiento=absences.number(value) if value is not None else None,semaforo=status(value,goal),evaluados=sum(p['cumplimiento'] is not None for p in persons),sin_evaluacion=sum(p['cumplimiento'] is None for p in persons),distribucion={color:sum(p['semaforo']==color for p in persons) for color in ['Verde','Naranjo','Rojo','Sin evaluación']},parcial=any(p['items_sin_evaluacion'] or not p['items_evaluados'] for p in persons),pesos_compatibles=all(i['peso'] is not None for i in items if i['cumplimiento'] is not None))

@require_http_methods(['GET'])
def overview(request):
    denied=access.gate(request)
    if denied:return denied
    if not access.manager(request.user) or not api.allowed(request.user,'ausencias','ver_equipo'):return api.error('Solo administrador y delegado con permiso de equipo pueden consultar el tablero colectivo.',403)
    try:
        if set(request.GET)-{'periodo','area','export'}:raise ValidationError('Filtros no permitidos. Se utiliza únicamente la delegación activa autorizada.')
        period=access.period(request.GET.get('periodo'));delegation=api.active_delegation(request);area=request.GET.get('area','').strip()
        if len(area)>100:raise ValidationError('Área inválida.')
        people=access.people(request).select_related('cargo')
        areas=sorted({u.cargo.area for u in people if u.cargo_id and u.cargo.area}) if not period.cerrado else []
        if period.cerrado:
            if area:raise ValidationError('El cierre no conserva áreas históricas. Consulta el consolidado completo de la delegación.')
            summaries=[s for s in period.parametros_cierre.get('ajustes_ausencia',[]) if s['delegacion']==delegation.pk]
            territories=[]
        else:
            if area:people=people.filter(cargo__area=area)
            people=list(people);summaries=[dict(absences.summary(delegation,u,period),area=u.cargo.area if u.cargo_id else '') for u in people]
            territories_by_key={}
            for row in Actividad.objects.filter(delegacion=delegation,autor__in=people,fecha__range=[period.fecha_inicio,period.fecha_fin]).values('sector').annotate(total=Count('pk')):
                label=' '.join((row['sector'] or '').split()) or 'Sin territorio';key=label.casefold()
                entry=territories_by_key.setdefault(key,dict(nombre=label,registradas=0));entry['registradas']+=row['total']
            territories=sorted(territories_by_key.values(),key=lambda r:(-r['registradas'],r['nombre'].casefold()))
        data=consolidate(summaries)

        # Indicadores mínimos de tablero delegacional (RC13)
        valid_items=[i for i in data.get('items',[]) if i.get('cumplimiento') is not None]
        metas_menor=sorted(valid_items,key=lambda x:D(str(x['cumplimiento_exacto'])))[:5]
        from .milestone_models import Hito
        today_date = timezone.localdate()
        is_past = today_date > period.fecha_fin or period.cerrado
        if is_past:
            hitos_base = Hito.objects.filter(delegacion=delegation, activo=True, fecha_inicio__gte=period.fecha_inicio, fecha_inicio__lte=period.fecha_fin)
            if area:
                hitos_base = hitos_base.filter(responsables__in=people).distinct() if people else Hito.objects.none()
            hitos_qs = list(hitos_base.order_by('fecha_inicio', 'id').values('id', 'nombre', 'fecha_inicio', 'estado')[:5])
            hitos_historicos = True
            hitos_nota = 'Vista histórica: hitos registrados en el período concluido. No constituyen hitos próximos vigentes a la fecha.'
        else:
            min_date = max(today_date, period.fecha_inicio)
            hitos_base = Hito.objects.filter(delegacion=delegation, activo=True, fecha_inicio__gte=min_date, fecha_inicio__lte=period.fecha_fin).exclude(estado__in=['Finalizado', 'Cancelado'])
            if area:
                hitos_base = hitos_base.filter(responsables__in=people).distinct() if people else Hito.objects.none()
            hitos_qs = list(hitos_base.order_by('fecha_inicio', 'id').values('id', 'nombre', 'fecha_inicio', 'estado')[:5])
            hitos_historicos = False
            hitos_nota = 'Próximos hitos institucionales vigentes a la fecha.'
        for h in hitos_qs:
            if h['fecha_inicio']: h['fecha_inicio'] = h['fecha_inicio'].isoformat()
        evolucion=[]
        from datetime import timedelta
        cur=period.fecha_inicio
        while cur<=period.fecha_fin:
            n_cur=min(cur+timedelta(days=6),period.fecha_fin)
            if period.cerrado:
                cnt=Actividad.objects.filter(delegacion=delegation,fecha__gte=cur,fecha__lte=n_cur,estado='Aprobada y pondera').count()
            else:
                cnt=Actividad.objects.filter(delegacion=delegation,autor__in=people,fecha__gte=cur,fecha__lte=n_cur,estado='Aprobada y pondera').count() if people else 0
            evolucion.append({'rango':f'{cur.isoformat()} a {n_cur.isoformat()}','actividades_ponderadas':cnt})
            cur=n_cur+timedelta(days=1)

        from .domain_models import Compromiso
        solicitudes_qs = Compromiso.objects.filter(
            delegacion=delegation,
            fecha_comprometida__range=[period.fecha_inicio, period.fecha_fin]
        )
        if area and people:
            solicitudes_qs = solicitudes_qs.filter(responsable__in=people)
        elif area and not people:
            solicitudes_qs = Compromiso.objects.none()

        estados_compromiso = ['Ingresado', 'Pendiente', 'En proceso', 'Realizado', 'Cerrado', 'No aplica']
        conteo_estados = {est: 0 for est in estados_compromiso}
        for row in solicitudes_qs.values('estado').annotate(total=Count('pk')):
            if row['estado'] in conteo_estados:
                conteo_estados[row['estado']] = row['total']

        vencidos_qs = solicitudes_qs.filter(
            fecha_comprometida__lt=today_date
        ).exclude(estado__in=['Realizado', 'Cerrado', 'No aplica'])
        total_vencidos = vencidos_qs.count()

        proximos_venc_qs = solicitudes_qs.filter(
            fecha_comprometida__gte=today_date,
            fecha_comprometida__lte=today_date + timedelta(days=7)
        ).exclude(estado__in=['Realizado', 'Cerrado', 'No aplica'])
        total_proximos = proximos_venc_qs.count()

        tubo_base_url = f'/pages/tubo-trabajo.html?desde={period.fecha_inicio.isoformat()}&hasta={period.fecha_fin.isoformat()}&delegacion={delegation.pk}'
        if area and people:
            people_ids = ','.join(str(p.pk) for p in people)
            tubo_base_url += f'&responsables={people_ids}'

        vencidos_hasta = min(today_date - timedelta(days=1), period.fecha_fin)
        tubo_vencidos_url = f'/pages/tubo-trabajo.html?desde={period.fecha_inicio.isoformat()}&hasta={vencidos_hasta.isoformat()}&plazo=vencido&excluir_cerrados=1&delegacion={delegation.pk}'
        if area and people:
            tubo_vencidos_url += f'&responsables={people_ids}'

        prox_desde = max(today_date, period.fecha_inicio)
        prox_hasta = min(today_date + timedelta(days=7), period.fecha_fin)
        tubo_proximos_url = f'/pages/tubo-trabajo.html?desde={prox_desde.isoformat()}&hasta={prox_hasta.isoformat()}&plazo=proximos_7dias&excluir_cerrados=1&delegacion={delegation.pk}'
        if area and people:
            tubo_proximos_url += f'&responsables={people_ids}'

        solicitudes_equipo = {
            'por_estado': conteo_estados,
            'total': sum(conteo_estados.values()),
            'vencidos': total_vencidos,
            'proximos_vencimientos_7dias': total_proximos,
            'enlaces': {
                'todos': tubo_base_url,
                'vencidos': tubo_vencidos_url,
                'proximos': tubo_proximos_url
            }
        }

        now_dt = timezone.localtime(timezone.now())
        fecha_actualizacion_str = now_dt.strftime('%d/%m/%Y %H:%M:%S')

        data.update(
            delegacion=delegation.nombre,periodo=period.nombre,cerrado=period.cerrado,areas=areas,area=area,territorios=territories,
            metas_menor_cumplimiento=metas_menor,hitos_proximos=hitos_qs,hitos_historicos=hitos_historicos,hitos_nota=hitos_nota,
            evolucion_trimestral=evolucion,
            solicitudes_equipo=solicitudes_equipo,
            fecha_actualizacion=fecha_actualizacion_str,
            fuente='Resultados conservados al cierre; sin reconstruir equipo ni territorios históricos.' if period.cerrado else 'Equipo activo autorizado y calendarios vigentes.',
            regla='Por ítem: suma del aporte reconocido (hasta 120 % con tope individual) / suma de metas ajustadas exactas. Ítems con ponderaciones individuales distintas consolidan el peso medio efectivo sin dejar resultados ambiguos. Índice consolidado: media de cumplimientos de las personas evaluadas, sin computar ausencias ni personas sin evaluación como cero falso. No es el puntaje integral del sistema.',
            territorios_nota='Distribución operativa de registros, sin porcentaje de cumplimiento: no existen metas territoriales asignadas. En períodos cerrados no se reconstruyen territorios con datos actuales.'
        )

        if request.GET.get('export')=='1':
            from io import BytesIO
            from django.http import HttpResponse
            from openpyxl import Workbook
            wb=Workbook();ws=wb.active;ws.title='Cumplimiento Colectivo'
            ws.append(['Reporte Oficial de Cumplimiento de Metas'])
            header_row=['Delegación',delegation.nombre,'Trimestre',period.nombre]
            if area:
                header_row.extend(['Área', area])
            ws.append(header_row)
            ws.append(['Fecha y hora de generación', timezone.localtime(timezone.now()).strftime('%Y-%m-%d %H:%M:%S')])
            ws.append(['Usuario solicitante', request.user.get_full_name() or request.user.username])
            ws.append(['Cumplimiento del Equipo',f"{data.get('cumplimiento') or 'Sin evaluación'} %",'Semáforo',data.get('semaforo')])
            ws.append([])
            ws.append(['Funcionario','Área','Cumplimiento %','Semáforo','Metas evaluadas'])
            for p in data.get('personas',[]):
                ws.append([p['nombre'],p.get('area') or '',p.get('cumplimiento'),p.get('semaforo'),p['items_evaluados']])
            ws.append([])
            ws.append(['Código Meta','Nombre Meta','Unidad','Meta Ajustada','Reconocido','Cumplimiento %','Semáforo'])
            for it in data.get('items',[]):
                ws.append([it['codigo'],it['nombre'],it['unidad'],it.get('meta'),it.get('reconocido'),it.get('cumplimiento'),it.get('semaforo')])
            ws.append([])
            ws.append(['Solicitudes y Compromisos del Equipo'])
            ws.append(['Total Compromisos', solicitudes_equipo['total'], 'Vencidos', solicitudes_equipo['vencidos'], 'Próximos 7 días', solicitudes_equipo['proximos_vencimientos_7dias']])
            ws.append(['Estado', 'Cantidad'])
            for est, cnt in solicitudes_equipo['por_estado'].items():
                ws.append([est, cnt])
            ws.append([])
            ws.append(['Evolución de Actividades Aprobadas que Ponderan'])
            ws.append(['Rango de fechas', 'Actividades ponderadas'])
            for ev in data.get('evolucion_trimestral', []):
                ws.append([ev['rango'], ev['actividades_ponderadas']])
            out=BytesIO();wb.save(out)
            res=HttpResponse(out.getvalue(),content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            res['Content-Disposition']=f'attachment; filename="cumplimiento-{delegation.codigo}-{period.nombre}.xlsx"'
            return res

        return api.ok(data)
    except (ValidationError,ValueError,TypeError) as ex:return access.failure(ex)
