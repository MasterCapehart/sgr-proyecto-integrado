/* Tablero de lectura: no altera actividades, metas ni calendarios. */
(() => {
 const el=(tag,cls,content)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(content instanceof Node)n.append(content);else if(content!==undefined)n.textContent=content;return n;};
 const fmt=new Intl.NumberFormat('es-CL',{maximumFractionDigits:2});
 const num=v=>v==null?'Sin evaluación':fmt.format(Number(v));
 const pct=v=>v==null?'Sin evaluación':num(v)+' %';
 let sequence=0;
 function table(parent,title,headers,rows){const section=el('section','card');section.append(el('h2','collective-title',title));const wrap=el('div','tablewrap'),t=el('table','collective-table'),head=el('thead'),tr=el('tr');headers.forEach(h=>{const th=el('th',null,h);th.scope='col';tr.append(th);});head.append(tr);const body=el('tbody');rows.forEach(values=>{const row=el('tr');values.forEach(v=>{const td=el('td');td.append(typeof v==='string'?document.createTextNode(v):v);row.append(td);});body.append(row);});if(!rows.length){const row=el('tr'),td=el('td','empty','No hay resultados para este contexto.');td.colSpan=headers.length;row.append(td);body.append(row);}t.append(head,body);wrap.append(t);section.append(wrap);parent.append(section);}
 function badge(color,label=color){return el('span','badge '+({Verde:'green',Naranjo:'amber',Rojo:'red'}[color]||''),label);}
 function render(r,target,periodId){
  target.replaceChildren();
  const noticeText = r.delegacion+' · '+r.periodo+' · '+r.fuente + (r.fecha_actualizacion ? ' · Actualizado: ' + r.fecha_actualizacion : '');
  target.append(el('p','notice neutral',noticeText));
  const stats=el('div','absence-metrics');
  for(const [label,value] of [['Índice colectivo de actividades',pct(r.cumplimiento)],['Personas evaluadas',r.evaluados+' de '+r.personas.length],['Sin evaluación',String(r.sin_evaluacion)],['Requieren atención',String(r.distribucion.Rojo+r.distribucion.Naranjo)]]){
    const card=el('section','absence-metric');
    card.append(el('h2',null,label),el('strong',null,value));
    stats.append(card);
  }
  target.append(stats);

  if(r.solicitudes_equipo){
    const sol=r.solicitudes_equipo;
    const solSection=el('section','card collective-commitments');
    solSection.append(el('h2',null,'Solicitudes y compromisos del equipo (Tubo de trabajo)'));
    const solGrid=el('div','absence-metrics');
    
    const cTotal=el('section','absence-metric');
    const aTotal=el('a',null,String(sol.total));
    aTotal.href=sol.enlaces.todos.startsWith('/') ? sol.enlaces.todos : '/'+sol.enlaces.todos;
    aTotal.style.textDecoration='underline';
    cTotal.append(el('h2',null,'Compromisos totales'),el('strong',null,aTotal));
    solGrid.append(cTotal);

    const cVencidos=el('section','absence-metric');
    const aVencidos=el('a',null,String(sol.vencidos));
    aVencidos.href=sol.enlaces.vencidos.startsWith('/') ? sol.enlaces.vencidos : '/'+sol.enlaces.vencidos;
    aVencidos.style.textDecoration='underline';
    if(sol.vencidos>0)aVencidos.style.color='#AD0000';
    cVencidos.append(el('h2',null,'Vencidos del equipo'),el('strong',null,aVencidos));
    solGrid.append(cVencidos);

    const cProx=el('section','absence-metric');
    const aProx=el('a',null,String(sol.proximos_vencimientos_7dias));
    aProx.href=sol.enlaces.proximos.startsWith('/') ? sol.enlaces.proximos : '/'+sol.enlaces.proximos;
    aProx.style.textDecoration='underline';
    cProx.append(el('h2',null,'Próximos a vencer (7 días)'),el('strong',null,aProx));
    solGrid.append(cProx);

    solSection.append(solGrid);

    const estadoEntries = Object.entries(sol.por_estado||{});
    if(estadoEntries.length){
      const statusWrap=el('div','tablewrap');
      const stTable=el('table','collective-table');
      const stHead=el('thead'), stTr=el('tr');
      ['Estado en el tubo', 'Cantidad de compromisos'].forEach(h=>{const th=el('th',null,h);th.scope='col';stTr.append(th);});
      stHead.append(stTr);
      const stBody=el('tbody');
      estadoEntries.forEach(([st, cnt])=>{
        const tr=el('tr');
        tr.append(el('td',null,badge(st==='Realizado'||st==='Cerrado'?'Verde':st==='En proceso'?'Naranjo':st==='Ingresado'||st==='Pendiente'?'Rojo':'Sin evaluación',st)), el('td',null,String(cnt)));
        stBody.append(tr);
      });
      stTable.append(stHead, stBody);
      statusWrap.append(stTable);
      solSection.append(statusWrap);
    }
    target.append(solSection);
  }

  if(r.parcial)target.append(el('p','notice neutral','Cobertura parcial: hay personas o ítems sin evaluación. No se cuentan como cero ni se incluyen en el índice. Revisa calendarios y metas antes de interpretar el resultado.'));
  if(!r.pesos_compatibles)target.append(el('p','notice neutral','Los pesos de algunos ítems no son compatibles entre personas; el índice global no se calcula. Consulta los resultados por ítem.'));
  const chart=el('section','card collective-chart');chart.append(el('h2',null,'Distribución del equipo'),el('p','help','Semáforo según el objetivo al día de cada persona. La falta de evaluación se muestra por separado.'));
  for(const [label,count] of Object.entries(r.distribucion)){const line=el('div','collective-bar');line.append(el('span',null,label));const progress=el('div','collective-track');progress.setAttribute('role','progressbar');progress.setAttribute('aria-valuemin','0');progress.setAttribute('aria-valuemax',String(Math.max(r.personas.length,1)));progress.setAttribute('aria-valuenow',String(count));progress.setAttribute('aria-label',label+': '+count+' personas');const fill=el('span',{'Verde':'green','Naranjo':'amber','Rojo':'red'}[label]||'neutral');fill.style.width=(count/Math.max(r.personas.length,1)*100)+'%';progress.append(fill);line.append(progress,el('strong',null,String(count)));chart.append(line);}target.append(chart);
  table(target,'Cumplimiento por ítem',['Ítem','Meta conjunta','Aporte reconocido','Exceso conservado','Cumplimiento','Semáforo','Cobertura'],r.items.map(i=>[i.codigo+' · '+i.nombre,num(i.meta),num(i.reconocido),num(i.exceso),pct(i.cumplimiento),badge(i.semaforo),i.evaluados+' evaluados · '+i.sin_evaluacion+' sin evaluación']));
  table(target,'Resultado individual del equipo',['Funcionario','Área actual','Índice individual','Semáforo','Ítems evaluados / sin evaluación','Consulta'],r.personas.map(p=>{const link=r.cerrado?el('span',null,'Resultado conservado al cierre'):el('a',null,'Ver detalle');if(!r.cerrado)link.href='semaforo.html?'+new URLSearchParams({funcionario:p.id,periodo:periodId});return [p.nombre,r.cerrado?'No conservada al cierre':p.area||'Sin área asignada',pct(p.cumplimiento),badge(p.semaforo),p.items_evaluados+' / '+p.items_sin_evaluacion,link];}));
  table(target,'Distribución de actividades por territorio',['Territorio registrado','Actividades registradas'],r.territorios.map(t=>[t.nombre,String(t.registradas)]));target.append(el('p','help',r.territorios_nota));

  if(r.metas_menor_cumplimiento&&r.metas_menor_cumplimiento.length){
   table(target,'Metas de menor cumplimiento (Prioridad de gestión)',['Código','Nombre','Cumplimiento','Semáforo'],r.metas_menor_cumplimiento.map(m=>[m.codigo,m.nombre,pct(m.cumplimiento),badge(m.semaforo)]));
  }
  if(r.evolucion_trimestral&&r.evolucion_trimestral.length){
   table(target,'Evolución de actividades aprobadas que ponderan',['Semana / Rango de fechas','Actividades aprobadas que ponderan'],r.evolucion_trimestral.map(e=>[e.rango,String(e.actividades_ponderadas)]));
  }
  if(r.hitos_proximos&&r.hitos_proximos.length){
   const hTitle = r.hitos_historicos ? 'Hitos del período (Vista histórica)' : 'Próximos hitos de la delegación';
   table(target,hTitle,['Hito institucional','Fecha inicio','Estado'],r.hitos_proximos.map(h=>[h.nombre,h.fecha_inicio||'Sin fecha',badge(h.estado)]));
  }

  const actions=el('div','collective-actions');actions.style.margin='20px 0';
  const btnExport=el('a','btn btn-secondary','📥 Descargar reporte de cumplimiento (XLSX)');
  const exportParams=new URLSearchParams({periodo:periodId,export:'1'});
  if(r.area)exportParams.set('area',r.area);
  btnExport.href='/api/cumplimiento/colectivo/?'+exportParams.toString();
  btnExport.style.display='inline-block';btnExport.style.padding='8px 16px';btnExport.style.backgroundColor='#AD0000';btnExport.style.color='#fff';btnExport.style.borderRadius='4px';btnExport.style.textDecoration='none';btnExport.style.fontWeight='bold';
  actions.append(btnExport);target.append(actions);

  const details=el('details','card collective-rule');details.append(el('summary',null,'Cómo se calcula y qué incluye'),el('p',null,r.regla),el('p',null,'Cada actividad conserva su trazabilidad. El aporte se limita primero al 120 % individual; no se usa el excedente para compensar a otra persona. El índice normaliza los pesos de los ítems evaluables; no incluye felicitaciones ni otros componentes. Verde: alcanza el objetivo al día; naranjo: al menos el 70 % de ese objetivo; rojo: por debajo. Cuando las metas comparten ponderaciones compatibles se calcula la media ponderada; si las ponderaciones difieren, se calcula la media efectiva de los funcionarios evaluados para evitar resultados ambiguos.'));target.append(details);
 }
 document.addEventListener('DOMContentLoaded',async()=>{
  const main=document.getElementById('main-content');
  try{
   await SGRSession;const options=await SGRApi.request('/api/ausencias/opciones/');
   main.replaceChildren(el('div','crumb','SGR / Seguimiento / Indicadores colectivos'),el('h1',null,'Indicadores colectivos'),el('p','sub','Cumplimiento del equipo en la delegación activa. Metas ajustadas, aportes validados y cobertura visible.'));
   const filters=el('div','card absence-filters');function select(label,id){const field=el('div','field'),l=el('label',null,label),n=el('select');l.htmlFor=id;n.id=id;field.append(l,n);filters.append(field);return n;}
   const period=select('Período de gestión','collective-period'),area=select('Equipo / área de trabajo','collective-area');
   for(const p of options.periodos)period.add(new Option(p.nombre+(p.cerrado?' · cerrado':''),p.id));const query=new URLSearchParams(location.search),chosen=options.periodos.find(p=>String(p.id)===query.get('periodo'))||options.periodos.find(p=>p.estado&&!p.cerrado)||options.periodos[0];period.value=chosen?.id||'';area.add(new Option('Todas las áreas',''));
   const target=el('div');target.id='collective-result';target.setAttribute('aria-live','polite');main.append(filters,target);
   async function load(){const stamp=++sequence;target.textContent='Calculando resultados del equipo…';if(!period.value){target.textContent='No hay períodos disponibles.';return;}
    try{const response=await SGRApi.request('/api/cumplimiento/colectivo/?'+new URLSearchParams({periodo:period.value,area:area.value}));if(stamp!==sequence)return;const r=response.data,old=area.value;area.replaceChildren(new Option('Todas las áreas',''));r.areas.forEach(a=>area.add(new Option(a,a)));area.value=old;area.disabled=r.cerrado;render(r,target,period.value);}catch(e){if(stamp===sequence)target.textContent=e.message;}}
   period.onchange=()=>{area.value='';load();};area.onchange=load;await load();
  }catch(e){main.textContent=e.message;}
 });
})();
