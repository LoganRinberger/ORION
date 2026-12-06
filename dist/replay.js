"use strict";
const {nominal,scenario,faultAt}=JSON.parse(document.getElementById("data").textContent);
const $=id=>document.getElementById(id);
const end=nominal.length-1;
const detected=scenario.find(row=>!row.in_eclipse&&row.solar_w<row.load_w)?.time_s;
let current=0,timer=null;
function chart(id,key,ticks,unit){
 const target=$(id);
 const w=target.clientWidth||700,h=145,l=56,r=w-16,t=24,b=110;
 const x=i=>l+(r-l)*i/end, y=n=>b-(b-t)*(n-ticks[0])/(ticks.at(-1)-ticks[0]);
 const path=rows=>rows.slice(0,current+1).map((v,i)=>(i?"L":"M")+x(i)+" "+y(v[key])).join(" ");
 const ticksY=ticks.map(n=>`<path class="grid" d="M${l} ${y(n)}H${r}"/><text x="${l-7}" y="${y(n)+4}" text-anchor="end">${n}</text>`).join("");
 const ticksX=[0,5,10,15].map(n=>`<text x="${x(n)}" y="135" text-anchor="middle">${n}s</text>`).join("");
 target.innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${id} chart through second ${current}, unit ${unit}">${ticksY}${ticksX}
 <path class="marker" d="M${x(faultAt)} 17V${b}"/><text class="faultlabel" x="${x(faultAt)}" y="13" text-anchor="middle">Fault · ${faultAt}s</text>
 <path class="cursor" d="M${x(current)} 24V${b}"/>
 <path class="trace nom" d="${path(nominal)}"/><path class="trace run" d="${path(scenario)}"/>
 <circle cx="${x(current)}" cy="${y(nominal[current][key])}" r="5" fill="#81e7ee"/>
 <circle cx="${x(current)}" cy="${y(scenario[current][key])}" r="3" fill="#ffb977"/></svg>`;
}
function render(){
 $("time").value=current;$("clock").textContent="T+"+String(current).padStart(2,"0")+" s / "+end+" s";
 $("back").disabled=current===0;$("forward").disabled=current===end;
 $("play").textContent=timer?"Pause":current===end?"Replay":"Play";
 for(const [id,rows] of [["nom",nominal],["run",scenario]]){
   $("solar-"+id).textContent=rows[current].solar_w+" W";
   $("battery-"+id).textContent=rows[current].battery_pct.toFixed(3)+"%";
 }
 const hit=detected!==undefined&&current>=detected;
 const note=$("event-note");
 const message=hit?`T+${detected} s: Solar fault detected. Output dropped to ${scenario[detected].solar_w} W while sunlit.`:"No unexpected power loss detected yet.";
 if(note.textContent!==message)note.textContent=message;
 note.dataset.fault=hit;
 chart("solar","solar_w",[0,60,120],"watts");
 chart("battery","battery_pct",[79.9,80,80.1,80.25],"percent");
}
function stop(){if(timer!==null){clearInterval(timer);timer=null;}}
function seek(value){stop();current=Math.min(end,Math.max(0,value));render();}
$("play").onclick=()=>{
 if(timer!==null){stop();render();return;}
 if(current===end)current=0;
 timer=setInterval(()=>{current++;if(current>=end)stop();render();},1000);
 render();
};
$("back").onclick=()=>seek(current-1);
$("forward").onclick=()=>seek(current+1);
$("reset").onclick=()=>seek(0);
$("time").oninput=e=>seek(Number(e.target.value));
window.addEventListener("resize",render);
render();
