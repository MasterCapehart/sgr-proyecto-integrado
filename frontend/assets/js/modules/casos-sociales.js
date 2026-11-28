/* Expediente social: lectura de las gestiones persistidas, sin recrear datos históricos. */
(() => {
 const node=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;};
 const date=value=>value?new Date(value.includes('T')?value:value+'T12:00:00').toLocaleDateString('es-CL'):'No registrada';
 let context,page=1,search='',pages=1;const main=()=>document.getElementById('main-content');
 function link(text,url){const a=node('a','button secondary',text);a.href=url;return a;}
 async function detail(code){try{const data=(await SGRApi.request('/api/casos-sociales/'+encodeURIComponent(code)+'/')).data;const section=main();section.replaceChildren(node('div','crumb','SGR / Gestión diaria / Expediente social'),node('h1',null,'Expediente '+data.codigo),node('p','sub',data.solicitante));
 const actions=node('div','toolbar');actions.style.marginBottom='16px';actions.append(link('Volver a expedientes','casos-sociales.html'));
 const isClosed=data.estado_general==='Cerrado';
 if(!isClosed&&data.gestiones.length<3&&context.permisos.includes('atenciones.crear'))actions.append(link('+ Registrar siguiente gestión','ingreso-atencion.html?caso='+encodeURIComponent(code)));
 if(!isClosed&&(context.permisos.includes('atenciones.editar')||context.permisos.includes('atenciones.crear'))){
  const btnCerrar=node('button','button secondary','Cerrar expediente sin beneficio');
  btnCerrar.type='button';btnCerrar.style.backgroundColor='#AD0000';btnCerrar.style.color='#fff';btnCerrar.style.fontWeight='bold';
  btnCerrar.onclick=async()=>{
   const todayStr=new Date().toISOString().slice(0,10);
   const {value:formValues}=await Swal.fire({
    title:'Cerrar expediente sin beneficio',
    html:'<div style="text-align:left;font-size:14px;">'+
      '<label style="display:block;margin-top:8px;font-weight:bold;">Motivo / Tipo de cierre *</label>'+
      '<select id="swal-motivo" class="swal2-input" style="width:100%;margin:6px 0;">'+
      '<option value="Cierre de caso: orientación completada sin beneficio">Orientación completada sin beneficio</option>'+
      '<option value="Cierre de caso: derivación a red externa">Derivación a red externa (salud / judicial / ministerial)</option>'+
      '<option value="Cierre de caso: no cumple requisitos normativos">No cumple requisitos normativos</option>'+
      '<option value="Cierre de caso: desistido">Desistido por el solicitante</option>'+
      '<option value="Cierre de caso: no procede">No procede entrega de beneficio</option>'+
      '</select>'+
      '<label style="display:block;margin-top:8px;font-weight:bold;">Fecha de cierre *</label>'+
      '<input id="swal-fecha" type="date" class="swal2-input" style="width:100%;margin:6px 0;" value="'+todayStr+'" max="'+todayStr+'">'+
      '<label style="display:block;margin-top:8px;font-weight:bold;">Observación fundamentada (opcional)</label>'+
      '<textarea id="swal-obs" class="swal2-textarea" style="width:100%;margin:6px 0;" placeholder="Detalle administrativo del término..." maxlength="2000"></textarea>'+
      '</div>',
    focusConfirm:false,showCancelButton:true,confirmButtonText:'Confirmar cierre',cancelButtonText:'Cancelar',
    preConfirm:()=>{
     const motivo=document.getElementById('swal-motivo').value;
     const fecha=document.getElementById('swal-fecha').value;
     const obs=document.getElementById('swal-obs').value.trim();
     if(!fecha){Swal.showValidationMessage('Indica la fecha de cierre.');return false;}
     return {resultado:motivo,motivo:obs||motivo,fecha_cierre:fecha};
    }
   });
   if(formValues){
    try{
     await SGRApi.send('/api/casos-sociales/'+encodeURIComponent(code)+'/cerrar/',{...formValues,_version:data.version});
     await Swal.fire('Cierre registrado','El expediente fue cerrado sin entrega de beneficio.','success');
     await detail(code);
    }catch(err){await Swal.fire('Error al cerrar expediente',err.message,'error');}
   }
  };
  actions.append(btnCerrar);
 }
 section.append(actions);
 if(isClosed){
  const banner=node('div','card');banner.style.borderLeft='6px solid #28a745';banner.style.backgroundColor='#f4fbf5';banner.style.padding='14px 18px';banner.style.marginBottom='16px';
  banner.innerHTML='<strong>Expediente Cerrado</strong> · Resultado: <em>'+(data.resultado||'Cerrado')+'</em> · Fecha de cierre: <strong>'+date(data.fecha_cierre)+'</strong>'+(data.cierre?.usuario_nombre?' · Autorizado por: <strong>'+data.cierre.usuario_nombre+'</strong>':'');
  section.append(banner);
 }
 const grid=node('div','social-stages');for(let i=1;i<=3;i++){const record=data.gestiones.find(g=>g.numero_gestion===i);const card=node('section','card'),head=node('div','cardhead');head.append(node('h2',null,['Primera gestión','Segunda gestión','Tercera gestión'][i-1]),node('span','badge '+(record?'green':''),record?'Registrada':'Sin registrar'));card.append(head);const body=node('div','body');if(!record)body.append(node('p','sub','Esta etapa aún no tiene un registro.'));else{const dl=node('dl','detail-list');const values=[['Folio',record.folio],['Fecha de registro',date(record.fecha_registro)],['Registrado por',record.usuario_nombre],['Tipo de atención',record.tipo_nombre],['Subatención',record.subatencion_nombre],['RUN',record.rut_solicitante||'No informado'],['Teléfono',record.telefono_solicitante||'No informado'],['Junta de vecinos',record.junta_vecinos||'No informada'],['Descripción',record.descripcion],['Gestión realizada',record.gestion_realizada||'No informada'],['Requiere visita',record.requiere_visita===null?'No informado':record.requiere_visita?'Sí':'No'],['Gestión de la etapa',record.tipo_gestion||'No especificada'],['Fecha programada de visita',date(record.fecha_visita_programada)],['Fecha de visita realizada',date(record.fecha_visita_realizada)],...(record.fecha_visita?[['Fecha heredada (sin clasificación)',date(record.fecha_visita)]]:[]),['Tubo de trabajo',record.compromiso?'Compromiso '+record.compromiso:'Sin vínculo'],['Entrega informe',date(record.fecha_entrega_informe)],['Entrega beneficio',date(record.fecha_entrega_beneficio)]];for(const [label,value] of values)dl.append(node('dt',null,label),node('dd',null,value));body.append(dl);if(record.actividad&&context.permisos.includes('actividades.ver'))body.append(link('Abrir registro y evidencias','desempeno.html?registro='+record.actividad));if(record.compromiso&&context.permisos.includes('compromisos.ver'))body.append(link('Abrir compromiso vinculado','compromiso-detalle.html?id='+record.compromiso));}card.append(body);grid.append(card);}section.append(grid,node('p','notice neutral','Cada etapa conserva su registro original, autor y fecha. El expediente admite un máximo de tres gestiones.'));}catch(e){main().replaceChildren(node('p','notice',e.message));}}
 async function load(){const target=document.getElementById('social-rows');try{const data=await SGRApi.request('/api/casos-sociales/?'+new URLSearchParams({search,page}));pages=data.total_pages;target.replaceChildren();for(const r of data.results){const tr=node('tr');for(const [key,label] of data.columnas){const value=r[key];tr.append(node('td',null,['fecha_ingreso','programada','realizada','informe','beneficio'].includes(key)?date(value):String(value??'—')));}const td=node('td');td.append(link('Abrir expediente','casos-sociales.html?caso='+encodeURIComponent(r.caso_social)));tr.append(td);target.append(tr);}if(!data.results.length){const tr=node('tr'),td=node('td',null,'No hay expedientes para este filtro.');td.colSpan=(data.columnas?.length||4)+1;tr.append(td);target.append(tr);}const head=document.getElementById('social-headers');head.replaceChildren();for(const [key,label] of data.columnas)head.append(node('th',null,label));head.append(node('th',null,'Acciones'));document.getElementById('social-count').textContent=data.count+' expedientes · Página '+page+' de '+pages;document.getElementById('social-prev').disabled=page<=1;document.getElementById('social-next').disabled=page>=pages;}catch(e){target.textContent=e.message;}}
 document.addEventListener('DOMContentLoaded',async()=>{try{context=await SGRSession;if(!context.permisos.includes('atenciones.ver')){main().textContent='No tienes permiso para consultar expedientes.';return;}const code=new URLSearchParams(location.search).get('caso');if(code){await detail(code);return;}const section=main();section.replaceChildren(node('div','crumb','SGR / Gestión diaria / Gestión social'),node('h1',null,'Gestión social'),node('p','sub','Consulta las gestiones sucesivas, visitas y entregas de cada caso de tu delegación.'));const card=node('section','card'),toolbar=node('div','toolbar'),label=node('label');label.append(node('span',null,'Buscar por código, solicitante o RUN'));const input=node('input');input.type='search';input.id='social-search';label.htmlFor=input.id;label.append(input);toolbar.append(label);if(context.permisos.includes('atenciones.crear'))toolbar.append(link('+ Registrar actividad o atención','registro-trabajo.html'));if(context.permisos.includes('atenciones.exportar')){const b=node('button','button secondary','Exportar a Excel');b.onclick=()=>location.assign('/api/casos-sociales/?export=1&search='+encodeURIComponent(search));toolbar.append(b);}card.append(toolbar);const wrap=node('div','tablewrap'),table=node('table');table.setAttribute('aria-label','Planilla de gestión social');table.className='social-matrix';const thead=node('thead'),tr=node('tr');tr.id='social-headers';for(const text of ['Código de caso','Solicitante','Gestiones','Último registro','Acciones'])tr.append(node('th',null,text));thead.append(tr);const tbody=node('tbody');tbody.id='social-rows';table.append(thead,tbody);wrap.append(table);card.append(wrap);const pager=node('div','pager'),count=node('span');count.id='social-count';count.setAttribute('aria-live','polite');pager.append(count);for(const [id,text,delta] of [['social-prev','Anterior',-1],['social-next','Siguiente',1]]){const button=node('button','button secondary',text);button.id=id;button.type='button';button.onclick=()=>{page+=delta;load();};pager.append(button);}card.append(pager);section.append(card);let timer;input.oninput=()=>{clearTimeout(timer);timer=setTimeout(()=>{page=1;search=input.value;load();},250);};await load();}catch(e){main().textContent=e.message;}});
})();
