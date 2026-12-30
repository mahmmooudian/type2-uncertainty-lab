"use strict";
const $=id=>document.getElementById(id);
const colors=['#66dfc4','#85a9ff','#ffce85','#f5a1c4','#b9a2ff','#98b4c6','#f3e87b'];
const fmt=(x,n=4)=>Number.isFinite(x)?Number(x).toFixed(n):"—";
const pct=x=>fmt(100*x,1)+'%';
const escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(url,data){
 const r=await fetch(url,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
 const j=await r.json();if(!r.ok)throw Error(typeof j.detail==='string'?j.detail:JSON.stringify(j.detail));return j;
}
function table(container,headers,rows){$(container).innerHTML='<table><thead><tr>'+headers.map(v=>'<th scope="col">'+escape(v)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+escape(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function chart(id,series,{xLabel='',yLabel='',percent=false,fixedY=null}={}){
 const el=$(id),W=Math.max(300,Math.min(800,Math.round(el.clientWidth||550))),H=W<450?225:260,L=W<450?55:67,R=18,T=14,B=49,pw=W-L-R,ph=H-T-B;
 const all=series.flatMap(s=>s.points.concat(s.lower||[],s.upper||[])).filter(p=>p.every(Number.isFinite));
 if(!all.length){el.textContent='No valid values.';return}
 let xmin=Math.min(...all.map(x=>x[0])),xmax=Math.max(...all.map(x=>x[0])),ymin=Math.min(...all.map(x=>x[1])),ymax=Math.max(...all.map(x=>x[1]));
 if(xmin===xmax)xmax=xmin+1;if(ymin===ymax){ymax+=.1;ymin-=.1}
 if(fixedY)[ymin,ymax]=fixedY;else {const pad=(ymax-ymin)*.07;ymin-=pad;ymax+=pad}
 const X=x=>L+(x-xmin)/(xmax-xmin)*pw,Y=y=>T+(ymax-y)/(ymax-ymin)*ph;
 const path=ps=>ps.map((p,i)=>(i?'L':'M')+X(p[0]).toFixed(2)+' '+Y(p[1]).toFixed(2)).join(' ');
 let svg='<svg role="img" aria-label="'+escape(yLabel+' by '+xLabel)+'" viewBox="0 0 '+W+' '+H+'"><g font-size="10" fill="#97abc5">';
 for(let i=0;i<=4;i++){const y=ymin+(ymax-ymin)*i/4;svg+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(y)+'" y2="'+Y(y)+'" stroke="#28364a"/><text x="'+(L-8)+'" y="'+(Y(y)+3)+'" text-anchor="end">'+escape(percent?pct(y):fmt(y,Math.abs(ymax)<.5?3:2))+'</text>'}
 const observedX=[...new Set(all.map(p=>p[0]))].sort((a,b)=>a-b);const ticks=observedX.length<=5?observedX:Array.from({length:5},(_,i)=>xmin+(xmax-xmin)*i/4);
 for(const x of ticks){svg+='<text x="'+X(x)+'" y="'+(H-B+18)+'" text-anchor="middle">'+escape(fmt(x,xmax<=1?2:0))+'</text>'}
 svg+='<text x="'+(L+pw/2)+'" y="'+(H-5)+'" text-anchor="middle">'+escape(xLabel)+'</text><text transform="translate(12 '+(T+ph/2)+') rotate(-90)" text-anchor="middle">'+escape(yLabel)+'</text></g>';
 series.forEach((s,i)=>{let color=s.color||colors[i%colors.length];if(s.lower&&s.upper){
 svg+='<path d="'+path(s.lower)+' '+path([...s.upper].reverse()).replace(/^M/,'L')+' Z" fill="'+color+'" opacity=".22"/>'}
 svg+='<path d="'+path(s.points)+'" fill="none" stroke="'+color+'" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round"/>';if(s.points.length<=12)s.points.forEach(p=>{svg+='<circle cx="'+X(p[0])+'" cy="'+Y(p[1])+'" r="3" fill="'+color+'"><title>'+escape(s.name+': '+fmt(p[1],5))+'</title></circle>'})});
 svg+='</svg><div class="legend">'+series.map((s,i)=>'<span><i style="background:'+(s.color||colors[i%colors.length])+'"></i>'+escape(s.name)+'</span>').join('')+'</div>';el.innerHTML=svg;
}
function metricsCards(id,items){$(id).innerHTML=items.map(([a,b,c])=>'<div class="metric"><label>'+escape(a)+'</label><strong>'+escape(b)+'</strong><small>'+escape(c)+'</small></div>').join('')}
function groupSeries(rows,g,field,x,labels){return labels.map(name=>({name,points:rows.filter(r=>r[g]===name).sort((a,b)=>a[x]-b[x]).map(r=>[r[x],r[field]])}))}
function download(name,data,type='application/json'){const a=document.createElement('a');const url=URL.createObjectURL(new Blob([data],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)}
function csv(rows){const keys=Object.keys(rows[0]);return keys.join(',')+'\n'+rows.map(row=>keys.map(k=>'"'+String(row[k]??'').replace(/"/g,'""')+'"').join(',')).join('\n')}
async function run(button,status,callback){
 const b=$(button);b.disabled=true;$(status).textContent='Running local computation…';
 try{await callback();$(status).textContent='Complete · measured output'}catch(e){$(status).textContent='Error: '+e.message}finally{b.disabled=false}
}
let researchResult=null, customSeries=null;
$('seriesfile').addEventListener('change',async e=>{try{
 const file=e.target.files[0];if(!file)return;if(file.size>2e6)throw Error('File must be under 2 MB');
 let lines=(await file.text()).trim().split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
 if(lines.length&& !Number.isFinite(Number(lines[0])))lines.shift();
 if(lines.length<600||lines.length>10000||lines.some(s=>!Number.isFinite(Number(s))||s.includes(',')))throw Error('Expected 600–10,000 single-column numeric rows');
 customSeries=lines.map(Number);$('fileStatus').textContent='Loaded '+customSeries.length+' observations. No data leaves this application.';
 }catch(err){customSeries=null;$('fileStatus').textContent=err.message}});
$('clearfile').onclick=()=>{customSeries=null;$('seriesfile').value='';$('fileStatus').textContent='Using synthetic data.'};
$('runresearch').onclick=()=>run('runresearch','research-status',async()=>{
 const r=await api('/api/research',{seed:Number($('rseed').value),repeats:Number($('rrepeats').value),scenario:$('rnoise').value,series:customSeries});
 researchResult=r;$('research-results').hidden=false;$('r-placeholder').hidden=true;$('downloadresearch').disabled=false;$('downloadtest').disabled=false;
 metricsCards('research-kpis',[['TRAIN WINDOWS',r.metadata.train_windows.toLocaleString(),'Clean · chronological'],['VALIDATION WINDOWS',r.metadata.validation_windows.toLocaleString(),'Width selection only'],['TEST WINDOWS',r.metadata.test_windows.toLocaleString(),'Held out'],['RULE BASE',String(r.metadata.rules),'80 fitted TSK coefficients']]);
 chart('testchart',groupSeries(r.test,'model','rmse','noise',['Persistence','Linear','T1','IT2-fixed','IT2-tuned','IT2-adaptive']),{xLabel:'Noise / training std',yLabel:'RMSE'});
 chart('widthchart',[0,.05,.1,.2,.3,.4].map(n=>({name:pct(n),points:r.validation.filter(x=>x.noise===n).map(x=>[x.width,x.rmse])})),{xLabel:'Mean center half-width',yLabel:'Validation RMSE'});
 const tuned=r.test.filter(x=>x.model==='IT2-tuned');
 chart('coverchart',[{name:'Empirical coverage',points:tuned.map(x=>[x.noise,x.coverage])}],{xLabel:'Noise / training std',yLabel:'Coverage',percent:true,fixedY:[0,1]});
 const trace=r.examples.find(x=>x.model==='IT2-tuned');
 chart('tracechart',[{name:'Actual',points:trace.actual.map((v,i)=>[i,v])},{name:'IT2 midpoint + FOU',points:trace.predicted.map((v,i)=>[i,v]),lower:trace.lower.map((v,i)=>[i,v]),upper:trace.upper.map((v,i)=>[i,v])}],{xLabel:'Test window',yLabel:'Sensor value'});
 table('pairedtable',['Noise','Selected width','RMSE difference','95% paired CI','IT2 wins'],r.paired.map(x=>[pct(x.noise),fmt(r.selected_widths.find(z=>z.noise===x.noise).width,3),fmt(x.mean_rmse_difference,6),x.ci95?x.ci95.map(v=>fmt(v,6)).join(' to '):'Not estimated',x.wins+'/'+x.repeats]));
 table('resulttable',['Noise','Model','RMSE','MAE','Width','Coverage'],r.test.map(x=>[pct(x.noise),x.model,fmt(x.rmse,6),fmt(x.mae,6),fmt(x.mean_width,5),pct(x.coverage)]));
});
$('downloadresearch').onclick=()=>download('type2-research.json',JSON.stringify(researchResult,null,2));
$('downloadtest').onclick=()=>download('type2-heldout-test.csv',csv(researchResult.test),'text/csv');
let probeSequence=0;
async function probe(){
 const seq=++probeSequence;const value=Number($('value').value),uncertainty=Number($('width').value);
 $('fval').textContent=fmt(value,2);$('fwidth').textContent=fmt(uncertainty,2);
 try{const r=await api('/api/probe',{value,uncertainty,method:$('method').value});if(seq!==probeSequence)return;
 const i=r.inference;metricsCards('probe-kpis',[['LOWER',fmt(i.left),'Type-reduced endpoint'],['MIDPOINT',fmt(i.crisp),'Point estimate'],['UPPER',fmt(i.right),'Type-reduced endpoint'],['WIDTH',fmt(i.width),i.iterations+' reducer iterations']]);
 chart('fouchart',r.bands.map((b,k)=>({name:['Low','Medium','High'][k],points:r.grid.map((x,i)=>[x,b.nominal[i]]),lower:r.grid.map((x,i)=>[x,b.lower[i]]),upper:r.grid.map((x,i)=>[x,b.upper[i]])})),{xLabel:'Normalized feature',yLabel:'Membership',fixedY:[0,1]});
 table('rulestable',['Rule terms','Lower firing','Upper firing','Consequent'],i.rules.map(r=>[r.antecedents.join(' / '),fmt(r.lower),fmt(r.upper),fmt(r.consequent)]));
 }catch(e){$('fouchart').textContent=e.message}
}
let timer;['value','width','method'].forEach(id=>$(id).oninput=()=>{clearTimeout(timer);timer=setTimeout(probe,120)});
$('runreducers').onclick=()=>run('runreducers','reducer-status',async()=>{
 const r=await api('/api/reducers');chart('reducerchart',[{name:'KM',points:r.map(x=>[x.rules,x.km_ms])},{name:'EKM',points:r.map(x=>[x.rules,x.ekm_ms])}],{xLabel:'Rules',yLabel:'Total milliseconds'});
 table('reducertable',['Rules','Cases','KM ms','EKM ms','Speedup','Max difference','Oracle error'],r.map(x=>[x.rules,x.cases,fmt(x.km_ms,2),fmt(x.ekm_ms,2),fmt(x.speedup,2)+'×',x.max_endpoint_error.toExponential(2),x.oracle_max_error.toExponential(2)]))
});
$('runextended').onclick=()=>run('runextended','extended-status',async()=>{
 const r=await api('/api/benchmark',{seed:Number($('bseed').value),uncertainty:Number($('bwidth').value),terms:Number($('bterms').value),slices:Number($('bslices').value),repeats:1});
 chart('extendedchart',groupSeries(r.summary,'model','rmse','noise',['T1','IT2-KM','IT2-EKM','GT2-zSlices']),{xLabel:'Noise / feature range',yLabel:'RMSE'});
 table('extendedtable',['Noise','Model','RMSE','MAE','Mean width','Coverage'],r.summary.map(x=>[pct(x.noise),x.model,fmt(x.rmse),fmt(x.mae),fmt(x.mean_width),pct(x.coverage)]))
});
$('runcontrol').onclick=()=>run('runcontrol','control-status',async()=>{
 const r=await api('/api/control',{noise:Number($('cnoise').value),uncertainty:Number($('cwidth').value)});
 chart('controlchart',[{name:'Reference',points:r.reference.map((v,i)=>[i,v])},...r.curves.map(c=>({name:c.model,points:c.state.map((v,i)=>[i,v])}))],{xLabel:'Time step',yLabel:'Plant state'});
 table('controltable',['Model','RMSE','MAE','Control variation'],r.curves.map(x=>[x.model,fmt(x.rmse),fmt(x.mae),fmt(x.control_variation)]))
});
function decision(){let l=Number($('dlow').value),u=Number($('dhigh').value),t=Number($('dthreshold').value);$('decision').textContent=l>u?'Invalid interval: lower must not exceed upper.':u<t?'Below threshold → continue monitoring.':l>t?'Above threshold → review potential action.':'Threshold intersects uncertainty interval → re-measure.'}
['dlow','dhigh','dthreshold'].forEach(id=>$(id).oninput=decision);decision();
document.querySelector('.nav.active').setAttribute('aria-current','page');
document.querySelectorAll('.nav').forEach(b=>b.onclick=()=>{document.querySelectorAll('.nav').forEach(x=>{x.classList.toggle('active',x===b);x.setAttribute('aria-current',x===b?'page':'false')});document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active',x.id===b.dataset.tab));if(b.dataset.tab==='fou'&&!$('probe-kpis').children.length)probe();window.scrollTo(0,0)});
api('/health').then(()=>$('health').textContent='Engine online').catch(()=>$('health').textContent='Engine unavailable');

// V2 evidence browser. All evidence is pulled from the packaged experiment artifact.
let fieldData=null,fieldRows=[];
function fieldRender(){
 if(!fieldData)return;
 const dataset=$('field-dataset').value,scenario=$('field-scenario').value,metric=$('field-metric').value;
 const source=fieldData.metadata.sources[dataset],folds=fieldData.folds.filter(x=>x.dataset===dataset);
 fieldRows=fieldData.summary.filter(x=>x.dataset===dataset&&x.scenario===scenario);
 const cases=[...new Set(fieldRows.map(x=>x.model))];
 metricsCards('field-kpis',[['RECORDED OBSERVATIONS',source.samples.toLocaleString(),source.unit],['MISSING OBSERVATIONS',source.missing.toLocaleString(),'No target imputation'],['TEST FOLDS',String(folds.length),'Non-overlapping test blocks'],['PERTURBATION REPEATS',String(fieldData.metadata.repeats),'Paired per noisy condition']]);
 chart('field-chart',groupSeries(fieldRows,'model',metric,'noise',cases),{xLabel:'Noise / train std',yLabel:metric.replaceAll('_',' '),percent:metric==='calibrated_coverage',fixedY:metric==='calibrated_coverage'?[0,1]:null});
 table('field-table',['Noise','Model','RMSE','MAE','Fuzzy coverage','Calibrated coverage','Calibrated width','Interval score'],fieldRows.map(x=>[pct(x.noise),x.model,fmt(x.rmse,3),fmt(x.mae,3),pct(x.coverage),pct(x.calibrated_coverage),fmt(x.calibrated_width,3),fmt(x.interval_score,3)]));
 const paired=fieldData.paired.filter(r=>r.dataset===dataset&&r.scenario===scenario);
 table('field-paired',['Noise','Baseline','Candidate','Relative RMSE change','Paired wins','Fold difference range'],paired.map(x=>[pct(x.noise),x.baseline,x.candidate,fmt(x.relative_improvement_pct,3)+'%',x.paired_wins+'/'+x.paired_runs,x.fold_range.map(v=>fmt(v,4)).join(' to ')]));
 table('field-folds',['Fold','Train windows','Validation windows','Calibration windows','Test windows','Fixed FOU','Causal gate widths'],folds.map(x=>[x.fold,x.train_rows,x.validation_rows,x.calibration_rows,x.test_rows,fmt(x.fixed_width,2),x.gate_widths.map(w=>fmt(w,2)).join(' / ')]));
 $('field-status').textContent='Complete · measured held-out evidence';$('field-export').disabled=!fieldRows.length;
}
async function loadField(){
 if(fieldData){fieldRender();return}
 try{fieldData=await api('/api/v2/field');fieldRender()}catch(e){$('field-status').textContent='Error: '+e.message}
}
['field-dataset','field-scenario','field-metric'].forEach(id=>$(id).onchange=fieldRender);
$('field-export').onclick=()=>download('type2-field-evidence.csv',csv(fieldRows),'text/csv');
document.querySelector('[data-tab="field"]').addEventListener('click',loadField);
$('runalpha').onclick=()=>run('runalpha','alpha-status',async()=>{
 const r=await api('/api/v2/alpha',{value:Number($('alpha-value').value),uncertainty:Number($('alpha-width').value),planes:Number($('alpha-planes').value)});
 metricsCards('alpha-kpis',[['OUTPUT CENTROID',fmt(r.centroid,6),'Layer-cake integration'],['SUPPORT',r.support.map(x=>fmt(x)).join(' – '),'Alpha = 0'],['CORE',fmt(r.core,6),'Alpha = 1'],['PLANES',String(r.planes),'Exact endpoints per plane']]);
 chart('alpha-chart',[{name:'Left α-cut',points:r.alpha.map((a,i)=>[r.left[i],a])},{name:'Right α-cut',points:r.alpha.map((a,i)=>[r.right[i],a])}],{xLabel:'Consequent output',yLabel:'Secondary grade',fixedY:[0,1]});
 table('alpha-table',['α','Lower','Upper','Width'],r.alpha.map((a,i)=>[fmt(a,3),fmt(r.left[i],6),fmt(r.right[i],6),fmt(r.right[i]-r.left[i],6)]));
});
$('runcert').onclick=()=>run('runcert','cert-status',async()=>{
 const r=await api('/api/v2/certified-control',{noise_bound:Number($('cert-noise').value),disturbance_bound:Number($('cert-disturbance').value),b:Number($('cert-b').value),kmax:Number($('cert-k').value)});
 const c=r.certificate;
 metricsCards('cert-kpis',[['CONTRACTION ρ',fmt(c.rho,4),'Must be < 1'],['ULTIMATE BOUND',fmt(c.ultimate_bound,4),'Constant reference'],['WORST INPUT',fmt(c.input_bound,4),'Bounded noise + disturbance'],['CERTIFICATE',c.stable?'VALID':'INVALID','Conditional scalar model']]);
 chart('cert-chart',r.curves.flatMap(x=>[{name:x.model+' error',points:x.error.map((v,i)=>[i,v])},{name:x.model+' proven envelope',points:x.bound.map((v,i)=>[i,v])}]),{xLabel:'Time step',yLabel:'Absolute error'});
 table('cert-table',['Model','Tracking RMSE','Maximum bound violation'],r.curves.map(x=>[x.model,fmt(x.rmse,6),fmt(x.max_bound_violation,10)]));
});
