(() => {
'use strict';
const core=globalThis.ORIONUpload, $=s=>document.getElementById(s), fmt=n=>n.toLocaleString(undefined,{maximumFractionDigits:2});
let current=[], selection=null, epoch=0, currentImage=null, currentName='';
const bridgeKind='orion-fits-v1', bridgeOrigin=location.origin;
function sendBridge(type,extra={}){
 if(parent!==window&&bridgeOrigin!=='null')parent.postMessage({kind:bridgeKind,type,...extra},bridgeOrigin);
}
function displayCrop(img, bandIndex, d){
 const pixels=img.cube?img.pixels:img.frame, offset=img.cube?bandIndex*img.w*img.h:0;
 const cx=Math.round(d.x),cy=Math.round(d.y), crop=new Float32Array(2304), v=[];
 crop.fill(NaN);
 for(let j=0;j<48;j++)for(let i=0;i<48;i++){
   const x=cx+i-24,y=cy+j-24;
   if(x>=0&&x<img.w&&y>=0&&y<img.h){
     const value=pixels[offset+y*img.w+x];
     if(Number.isFinite(value)){crop[j*48+i]=value;v.push(value);}
   }
 }
 if(v.length<10)return new Uint8Array(2304);
 v.sort((a,b)=>a-b);
 const lo=v[Math.floor((v.length-1)*.05)],hi=v[Math.floor((v.length-1)*.995)],range=Math.max(hi-lo,1e-10);
 return Uint8Array.from(crop,x=>Number.isFinite(x)?Math.round(255*Math.sqrt(Math.max(0,Math.min(1,(x-lo)/range)))):0);
}
function publish(extra={}){
 const selected=selection===null?null:current[selection], bands=currentImage?(currentImage.cube?['u','g','r','i','z']:['image']):[];
 const data={generation:epoch,filename:currentName,bands,selected:selected?.id??null,
   detections:current.map(({id,x,y,result,reason})=>({id,x,y,result,reason})),
   cutouts:selected?bands.map((_,i)=>displayCrop(currentImage,i,selected)):[],...extra};
 sendBridge('publish',{state:data});
}
window.addEventListener('message',event=>{
 const m=event.data;
 if(event.origin!==bridgeOrigin||event.source!==parent||!m||m.kind!==bridgeKind)return;
 if(m.type==='connected'){
   $('upload-inspect').hidden=false;
   return;
 }
 if(m.type!=='select')return;
 const i=current.findIndex(d=>d.id===m.id);
 if(i!==-1)pick(i);
});
const file=$('upload-file'), status=$('upload-status'), svg=$('upload-overlay'), source=$('upload-source'), box=$('upload-result');
async function readFits(blob){
 if(blob.size>core.limit)throw Error('File exceeds the 64 MiB limit.');
 const magic=new Uint8Array(await blob.slice(0,2).arrayBuffer());
 if(magic[0]!==31||magic[1]!==139)return blob.arrayBuffer();
 if(!globalThis.DecompressionStream)throw Error('This browser cannot open .gz files; unzip it first.');
 const stream=blob.stream().pipeThrough(new DecompressionStream('gzip')).getReader(), parts=[];
 let total=0;
 for(;;){
   const {done,value}=await stream.read();if(done)break;
   total+=value.length;if(total>core.limit){await stream.cancel();throw Error('The decompressed FITS exceeds 64 MiB.');}
   parts.push(value);
 }
 return new Blob(parts).arrayBuffer();
}
function pick(i){
 const d=current[i];if(!d)return;
 selection=i;source.value=String(i);
 for(const el of svg.querySelectorAll('circle'))el.classList.toggle('selected',el.dataset.i===String(i));
 const desc=d.result?d.result.guess+' · '+(100*d.result.score).toFixed(1)+'% top model score':'Not scored · '+d.reason;
 $('upload-details').textContent=d.id+' | '+desc+' | Pixel x '+fmt(d.x)+', y '+fmt(d.y)+', 0-based FITS array coordinates';
 publish();
}
async function run(label, load){
 const token=++epoch;
 box.hidden=true;current=[];selection=null;currentImage=null;currentName=label;status.textContent='Reading '+label+'…';
 publish({loading:true});
 try{
   const bytes=await readFits(await load());if(token!==epoch)return;
   const img=core.parse(bytes), bg=core.stats(img.frame);
   const work=img.cube?img:core.removeLocalBackground(img);
   const found=core.detect(work,img.cube?bg:core.stats(work.frame));
   const canvas=$('upload-canvas');canvas.width=img.w;canvas.height=img.h;
   const ctx=canvas.getContext('2d'), im=ctx.createImageData(img.w,img.h);
   for(let i=0;i<img.frame.length;i++){
     const v=255*Math.sqrt(Math.max(0,Math.min(1,(img.frame[i]-bg.lo)/(bg.hi-bg.lo))))||0;
     im.data[i*4]=im.data[i*4+1]=im.data[i*4+2]=v;im.data[i*4+3]=255;
   }
   ctx.putImageData(im,0,0);
   const max=200;svg.setAttribute('viewBox','0 0 '+img.w+' '+img.h);svg.replaceChildren();source.replaceChildren();
   currentImage=img;
   current=found.slice(0,max).map((d,i)=>{
      const result=core.classify(core.features(img,d.x,d.y),globalThis.ORION_UPLOAD_MODEL);
      return {...d,result,id:'UP-'+String(i+1).padStart(3,'0'),
              reason:img.cube?'crop incomplete or too faint':'single-band image'};
   });
   current.forEach((d,i)=>{
     const c=document.createElementNS('http://www.w3.org/2000/svg','circle');
     c.setAttribute('cx',d.x);c.setAttribute('cy',d.y);c.setAttribute('r',Math.max(4,d.r*2));
     c.dataset.i=i;c.addEventListener('click',()=>pick(i));svg.append(c);
     source.add(new Option(d.id,i));
   });
   source.disabled=!current.length;$('upload-csv').disabled=!current.length;
   box.hidden=false;
   $('upload-details').textContent='No candidates passed the brightness threshold.';
   if(current.length)pick(0);else publish();
   const scored=current.filter(d=>d.result).length;
   status.textContent=label+' · '+img.w+' × '+img.h+' · '+found.length+' candidate detections'
     +(found.length>max?' (showing '+max+' brightest)':'')+' · '+scored+' model scores. '+(img.cube?'Preview: SDSS r band.':'Preview: single image.');
 }catch(e){if(token===epoch){status.textContent='Could not analyze the file: '+e.message;publish({error:e.message});}}
}
file.addEventListener('change',()=>{const f=file.files[0];if(f)run(f.name,async()=>f);});
$('upload-example').addEventListener('click',()=>{file.value='';run('SDSS sample',async()=>{
 const response=await fetch('upload-example.fits');if(!response.ok)throw Error('Sample is unavailable.');return response.blob();
});});
$('upload-inspect').addEventListener('click',()=>sendBridge('open'));
source.addEventListener('change',()=>pick(Number(source.value)));
$('upload-csv').addEventListener('click',()=>{
 const lines=['id,x,y,area_pixels,peak_snr,guess,top_score,not_scored_reason',
 ...current.map(d=>[d.id,d.x.toFixed(3),d.y.toFixed(3),d.area,d.snr.toFixed(2),d.result?.guess??'Not scored',
 d.result?.score.toFixed(6)??'',d.result?'':d.reason].join(','))];
 const link=document.createElement('a'), url=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'text/csv'}));
 link.href=url;link.download='orion-upload-detections.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
})();
