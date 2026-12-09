"use strict";
const d=globalThis.ORION_DEMO, {infer,decode}=globalThis.ORION;
const $=key=>document.getElementById(key);
const bands=["u","g","r","i","z"], classes=d.classes;
const scores=d.samples.map(s=>infer(decode(s.input),d.weights));
function lookup(i){
 const p=scores[i], c=p[0]>=p[1]?0:1, ref=d.samples[i].reference;
 return {p,ref,c,score:p[c],label:p[c]>=d.threshold?classes[c]:"Unsure", agree:c===ref};
}
let selected=0;
function filtered(){
 return d.samples.map((_,i)=>i).filter(i=>{
 const r=lookup(i), f=$("filter").value;
 return f==="all"||f==="miss"&&!r.agree||f==="unsure"&&r.label==="Unsure";
 });
}
function refreshList(){
 const ids=filtered();
 if(!ids.includes(selected))selected=ids[0];
 $("sample").replaceChildren(...ids.map(i=>new Option("Source "+String(i+1).padStart(2,"0"),String(i))));
 $("sample").value=selected;
 $("count").textContent=ids.length+" of "+d.samples.length+" sources";
 render();
}
function render(){
 const s=d.samples[selected], r=lookup(selected), band=Number($("band").value), show=$("reference").checked;
 const image=Uint8Array.from(atob(s.display[band]),c=>c.charCodeAt(0)), cv=$("frame");
 const ctx=cv.getContext("2d"), pix=ctx.createImageData(48,48);
 for(let i=0;i<image.length;i++){pix.data.set([image[i],image[i],image[i],255],i*4);}
 ctx.putImageData(pix,0,0);
 cv.setAttribute("aria-label","SDSS source "+(selected+1)+" in "+bands[band]+" band");
 $("source-title").textContent="Source "+String(selected+1).padStart(2,"0")+" · "+bands[band]+" band";
 $("class").textContent=r.label;
 $("class").dataset.kind=r.label.toLowerCase();
 $("top").textContent=(r.label==="Unsure"?"Below 0.80 cutoff. Top score: ":"Top score: ")+r.score.toFixed(3);
 $("truth").textContent=show?classes[r.ref]:"Hidden";
 $("outcome").textContent=show?(r.label==="Unsure"?"Model abstained":r.agree?"Agrees with reference":"Disagrees with reference"):"Turn on the reference to compare";
 $("outcome").dataset.status=!show?"hidden":r.label==="Unsure"?"unsure":r.agree?"match":"miss";
 for(const [i,key] of [[0,"galaxy"],[1,"star"]]){
  $(key+"-bar").value=r.p[i];$(key+"-score").textContent=r.p[i].toFixed(3);
 }
 const ids=filtered();$("back").disabled=ids.indexOf(selected)<=0;$("next").disabled=ids.indexOf(selected)>=ids.length-1;
}
$("sample").onchange=e=>{selected=Number(e.target.value);render();};
$("filter").onchange=refreshList;$("band").onchange=render;$("reference").onchange=render;
for(const [key,by] of [["back",-1],["next",1]])$(key).onclick=()=>{const ids=filtered();selected=ids[ids.indexOf(selected)+by];$("sample").value=selected;render();};
$("headline").textContent=scores.filter((_,i)=>lookup(i).agree).length+" / "+scores.length;
$("abstain").textContent=scores.filter((_,i)=>lookup(i).label==="Unsure").length;
$("misses").textContent=scores.filter((_,i)=>!lookup(i).agree&&lookup(i).label!=="Unsure").length;
refreshList();
