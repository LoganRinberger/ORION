(() => {
'use strict';
const kind='orion-fits-v1', origin=location.origin;
if(origin==='null')return;
const observation=document.querySelector('#observation iframe');
const classifier=document.querySelector('#classifier iframe');
if(!observation||!classifier)return;
let latest=null, wantsUpload=false;
function post(frame,type,extra={}){
 frame.contentWindow?.postMessage({kind,type,...extra},origin);
}
window.addEventListener('message',event=>{
 const m=event.data;
 if(event.origin!==origin||!m||m.kind!==kind)return;
 if(event.source===observation.contentWindow){
   if(m.type==='publish'){
     latest=m.state;
     post(observation,'connected');
     post(classifier,'snapshot',{state:latest,open:wantsUpload});
   }else if(m.type==='open'){
     wantsUpload=true;
     document.getElementById('tab-classifier')?.click();
     post(classifier,'snapshot',{state:latest,open:true});
   }
 }else if(event.source===classifier.contentWindow){
   if(m.type==='ready'){
     post(classifier,'snapshot',{state:latest,open:wantsUpload});
   }else if(m.type==='shown'){
     wantsUpload=false;
   }else if(m.type==='select'&&typeof m.id==='string'&&/^UP-\d{3}$/.test(m.id)){
     post(observation,'select',{id:m.id});
   }else if(m.type==='back'){
     document.getElementById('tab-observation')?.click();
   }
 }
});
})();
