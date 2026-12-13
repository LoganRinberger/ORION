(() => {
'use strict';
const core=globalThis.ORIONUpload, $=s=>document.getElementById(s), fmt=n=>n.toLocaleString(undefined,{maximumFractionDigits:2});
let current=[], selection=null, epoch=0;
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
}
async function run(label, load){
 const token=++epoch;
 box.hidden=true;current=[];selection=null;status.textContent='Reading '+label+'…';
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
   if(current.length)pick(0);
   const scored=current.filter(d=>d.result).length;
   status.textContent=label+' · '+img.w+' × '+img.h+' · '+found.length+' candidate detections'
     +(found.length>max?' (showing '+max+' brightest)':'')+' · '+scored+' model scores. '+(img.cube?'Preview: SDSS r band.':'Preview: single image.');
 }catch(e){if(token===epoch)status.textContent='Could not analyze the file: '+e.message;}
}
file.addEventListener('change',()=>{const f=file.files[0];if(f)run(f.name,async()=>f);});
$('upload-example').addEventListener('click',()=>{file.value='';run('SDSS sample',async()=>{
 const response=await fetch('upload-example.fits');if(!response.ok)throw Error('Sample is unavailable.');return response.blob();
});});
source.addEventListener('change',()=>pick(Number(source.value)));
$('upload-csv').addEventListener('click',()=>{
 const lines=['id,x,y,area_pixels,peak_snr,guess,top_score,not_scored_reason',
 ...current.map(d=>[d.id,d.x.toFixed(3),d.y.toFixed(3),d.area,d.snr.toFixed(2),d.result?.guess??'Not scored',
 d.result?.score.toFixed(6)??'',d.result?'':d.reason].join(','))];
 const link=document.createElement('a'), url=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'text/csv'}));
 link.href=url;link.download='orion-upload-detections.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
const form=$('redshift-form'), answer=$('shift-result');
function estimate(){
 const direct=$('shift-z'), rest=$('shift-rest'), observed=$('shift-observed');
 const pairs=rest.value!==''||observed.value!=='';
 if(pairs&&direct.value!==''){answer.textContent='Use either a redshift or a wavelength pair, not both.';return;}
 if(pairs&&!(rest.valueAsNumber>0&&observed.valueAsNumber>0)){answer.textContent='Enter both positive wavelengths in the same units.';return;}
 const z=pairs?observed.valueAsNumber/rest.valueAsNumber-1:direct.valueAsNumber;
 if(!Number.isFinite(z)||z<=-1){answer.textContent='Enter a measured redshift greater than −1, or a wavelength pair.';return;}
 const tag='z = '+z.toFixed(5)+' · ';
 if(z<=0){answer.textContent=tag+(z<0?'Blueshift':'No shift')+'. No cosmological distance inferred.';return;}
 if(z<.01){answer.textContent=tag+'Redshift is too small for a useful estimate here: local motion can dominate.';return;}
 const estimate=core.cosmology(z);
 if(!estimate){answer.textContent=tag+'Outside this calculator’s range (0.01 ≤ z ≤ 10).';return;}
 answer.textContent=tag+'Comoving distance ≈ '+fmt(estimate.mpc)+' Mpc · light travel time ≈ '+fmt(estimate.gyr)+' billion years. This is not the object’s age.';
}
form.addEventListener('submit',e=>{e.preventDefault();estimate();});
$('shift-example').addEventListener('click',()=>{$('shift-z').value='';$('shift-rest').value='6563';$('shift-observed').value='6850';estimate();});
})();
