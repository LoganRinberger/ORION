(() => {
'use strict';
const $=id=>document.getElementById(id), origin=location.origin, kind='orion-fits-v1';
let state=null, mode='demo', generation=null, activeBand=null;
const source=$('inspect-source'), band=$('inspect-band'), canvas=$('inspect-canvas');
const intro=$('identifier-intro'), demoIntro=intro?.textContent;
function send(type, extra={}){
 if(parent!==window&&origin!=='null')parent.postMessage({kind,type,...extra},origin);
}
function options(select, data, value){
 select.replaceChildren(...data.map(([key,label])=>new Option(label,key)));
 if(value!==null&&data.some(([key])=>String(key)===String(value)))select.value=value;
}
function selectMode(next){
 mode=next;
 if(intro)intro.textContent=mode==='demo'?demoIntro:'Inspect detections from the FITS file you opened in Sky Observation.';
 $('inspect-demo').setAttribute('aria-pressed',String(mode==='demo'));
 $('inspect-local').setAttribute('aria-pressed',String(mode==='upload'));
 $('inspect-demo-panel').hidden=mode!=='demo';
 $('inspect-upload-panel').hidden=mode!=='upload';
}
function render(){
 const s=state, d=s?.detections?.find(x=>x.id===s.selected);
 $('inspect-result').hidden=!d;
 $('inspect-file').textContent=s?.loading?'Analyzing '+s.filename+'…':s?.error?'No results: '+s.error:s?.filename?
   s.filename+' · '+(s.detections.length||'No')+' visible detection'+(s.detections.length===1?'':'s'):'Choose a FITS file in Sky Observation to inspect it here.';
 if(!d)return;
 if(generation!==s.generation){generation=s.generation;activeBand=s.bands.includes('r')?'r':s.bands[0];}
 if(!s.bands.includes(activeBand))activeBand=s.bands[0];
 options(source,s.detections.map(x=>[x.id,x.id]),s.selected);
 options(band,s.bands.map(x=>[x,x==='image'?'Single image':x+' band']),activeBand);
 const ib=s.bands.indexOf(activeBand), ctx=canvas.getContext('2d');
 const im=ctx.createImageData(48,48), pixels=s.cutouts?.[ib];
 for(let i=0;i<48*48;i++){
   im.data[i*4]=im.data[i*4+1]=im.data[i*4+2]=pixels?.[i]??0;
   im.data[i*4+3]=255;
 }
 ctx.putImageData(im,0,0);
 canvas.setAttribute('aria-label',d.id+' in '+(activeBand==='image'?'the uploaded single image':activeBand+' band'));
 $('inspect-caption').textContent='48 × 48 display crop centered on '+d.id+'. Changing the preview band does not change the score.';
 $('inspect-verdict').textContent=d.result?.guess??'Not scored';
 $('inspect-scores').textContent=d.result?
   'Galaxy '+(d.result.galaxy*100).toFixed(1)+'% · Star '+((1-d.result.galaxy)*100).toFixed(1)+'%':d.reason;
 $('inspect-provenance').textContent=d.result?
   'Experimental five-band upload model. These scores are not calibrated probabilities.':'No classification was run on this detection.';
 $('inspect-position').textContent='Pixel x '+d.x.toFixed(2)+', y '+d.y.toFixed(2)+' (0-based FITS array coordinates).';
}
$('inspect-demo').onclick=()=>selectMode('demo');
$('inspect-local').onclick=()=>{selectMode('upload');render();};
$('inspect-back').onclick=()=>send('back');
source.onchange=()=>send('select',{id:source.value});
band.onchange=()=>{activeBand=band.value;render();};
window.addEventListener('message',event=>{
 const m=event.data;
 if(event.origin!==origin||event.source!==parent||!m||m.kind!==kind||m.type!=='snapshot')return;
 const firstValid=!!m.state?.filename&&!m.state.loading&&!m.state.error&&m.state.generation!==generation;
 state=m.state;
 if(m.open||firstValid)selectMode('upload');
 render();
 if(m.open)send('shown');
 // Empty runs have a generation, too, so reopening cannot override the user's next tab choice.
 if(state&&!state.loading)generation=state.generation;
});
send('ready');
})();
