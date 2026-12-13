"use strict";
const $=id=>document.getElementById(id);
const scenarios=JSON.parse($("data").textContent);
let mode="eclipse",current=0,timer=null;
const run=()=>scenarios[mode].samples;
const timeLabel=s=>s<60?s+" s":Math.floor(s/60)+":"+String(s%60).padStart(2,"0");
const faultAt=cases=>cases.find(r=>!r.in_eclipse&&r.solar_w<r.load_w)?.time_s;
function history(rows,n){
 const entries=[];
 for(let i=0;i<=n;i++){
   const a=rows[i],b=rows[i-1];
   if(!b)entries.push([a.time_s,"Event",a.in_eclipse?"Replay starts in Earth’s shadow.":"Replay starts in sunlight."]);
   else if(a.in_eclipse!==b.in_eclipse)entries.push([a.time_s,"Event",a.in_eclipse?"Entered eclipse. Solar output fell to zero as expected.":"Returned to sunlight. Solar power is back."]);
   if(!a.in_eclipse&&a.solar_w<a.load_w&&(!b||b.in_eclipse||b.solar_w>=b.load_w)){
     entries.push([a.time_s,"Event","Solar array output fell to "+a.solar_w+" W in sunlight."]);
     entries.push([a.time_s,"ORION alert","Low solar output while sunlit."]);
   }
 }
 return entries;
}
function chart(id,key,ticks,unit){
 const target=$(id), rows=run(), nominal=scenarios[mode].nominal;
 const w=target.clientWidth||650,h=145,l=50,r=w-22,t=24,b=108;
 const duration=rows.at(-1).time_s;
 const x=s=>l+(r-l)*s/duration, y=n=>b-(b-t)*(n-ticks[0])/(ticks.at(-1)-ticks[0]);
 const path=data=>data.slice(0,current+1).map((v,i)=>(i?"L":"M")+x(v.time_s)+" "+y(v[key])).join(" ");
 const ticksY=ticks.map(n=>`<path class="grid" d="M${l} ${y(n)}H${r}"/><text x="${l-7}" y="${y(n)+4}" text-anchor="end">${n}</text>`).join("");
 const marks=mode==="fault"?[0,5,10,15]:[0,1800,3600,5400,6300];
 const ticksX=marks.map(n=>`<text x="${x(n)}" y="133" text-anchor="middle">${mode==="fault"?n+"s":n/60+"m"}</text>`).join("");
 const alarm=faultAt(rows), step=rows[current];
 const faultMarker=alarm===undefined?"":`<path class="marker" d="M${x(alarm)} 17V${b}"/><text class="faultlabel" x="${x(alarm)}" y="13" text-anchor="middle">Fault · ${alarm}s</text>`;
 target.innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${id} chart through ${timeLabel(step.time_s)}, unit ${unit}">${ticksY}${ticksX}${faultMarker}
 <path class="cursor" d="M${x(step.time_s)} 24V${b}"/>
 ${nominal?`<path class="trace nom" d="${path(nominal)}"/><circle cx="${x(step.time_s)}" cy="${y(nominal[current][key])}" r="5" fill="#81e7ee"/>`:""}
 <path class="trace ${nominal?"run":"nom"}" d="${path(rows)}"/><circle cx="${x(step.time_s)}" cy="${y(step[key])}" r="4" fill="${nominal?"#ffb977":"#81e7ee"}"/></svg>`;
}
function showScene(row){
 const theta=(row.orbit_phase_pct/100*360+63)*Math.PI/180;
 $("craft").style.transform=`translate(${260+150*Math.cos(theta)}px,${126+57*Math.sin(theta)}px)`;
 const net=row.solar_w-row.load_w;
 const state=row.in_eclipse?"eclipse":net<0?"degraded":"generating";
 $("craft").dataset.power=state;$("scene-status").dataset.power=state;
 $("scene-status").textContent=row.in_eclipse?"In eclipse · expected":net<0?"Sunlit · solar fault":"Sunlit · normal";
 $("scene-clock").textContent="T+"+timeLabel(row.time_s);
 $("scene-solar").textContent=row.solar_w+" W";
 $("scene-battery").textContent=row.battery_pct.toFixed(2)+"%";
 $("battery-meter").value=row.battery_pct;
 $("battery-flow").textContent=net>0?(row.battery_pct>=100?"Full · surplus power":`Charging · +${net} W`):net<0?`Powering systems · ${-net} W out`:"Holding steady";
 $("scene-load").textContent=row.load_w+" W";
}
function render(){
 const rows=run(), end=rows.length-1, row=rows[current], nominal=scenarios[mode].nominal;
 $("time").max=end;$("time").value=current;
 $("time").setAttribute("aria-valuetext","T + "+timeLabel(row.time_s));
 $("clock").textContent="T+"+timeLabel(row.time_s)+" / "+timeLabel(rows[end].time_s);
 $("back").disabled=current===0;$("forward").disabled=current===end;
 $("play").textContent=timer?"Pause":current===end?"Replay":"Play";
 $("scenario-info").textContent=mode==="eclipse"?"A compressed replay of one 95-minute toy orbit, plus 10 minutes back in sunlight. Frames show five-minute steps and the exact eclipse boundary.":"One second per frame. The solar array fails at T+7 s while still in sunlight. Compare it with the healthy baseline.";
 document.querySelectorAll(".baseline").forEach(e=>e.hidden=!nominal);
 $("solar-label").textContent=nominal?"Fault run":"Normal orbit";
 $("solar-run").textContent=row.solar_w+" W";
 $("battery-run").textContent=row.battery_pct.toFixed(3)+"%";
 if(nominal){$("solar-nom").textContent=nominal[current].solar_w+" W";$("battery-nom").textContent=nominal[current].battery_pct.toFixed(3)+"%";}
 const entries=history(rows,current), alert=entries.some(x=>x[1]==="ORION alert");
 const note=$("event-note");note.dataset.fault=alert;
 const summary=alert?"Alert: low solar power in sunlight.":row.in_eclipse?"No fault alert: zero solar power is expected in eclipse.":"No unexpected power loss.";
 if(note.textContent!==summary)note.textContent=summary;
 const log=$("mission-log");
 log.replaceChildren(...entries.map(([s,label,detail])=>{
   const li=document.createElement("li"), kind=document.createElement("strong");
   kind.textContent="T+"+timeLabel(s)+" · "+label+": ";
   li.append(kind,detail);return li;
 }));
 showScene(row);
 chart("solar","solar_w",[0,60,120],"watts");
 chart("battery","battery_pct",mode==="fault"?[79.9,80,80.1,80.25]:[60,70,80,90,100],"percent");
}
function stop(){if(timer!==null){clearInterval(timer);timer=null;}}
function seek(value){stop();current=Math.min(run().length-1,Math.max(0,value));render();}
$("play").onclick=()=>{
 if(timer!==null){stop();render();return;}
 if(current===run().length-1)current=0;
 timer=setInterval(()=>{current++;if(current>=run().length-1)stop();render();},mode==="fault"?1000:700);
 render();
};
$("mode").onchange=e=>{if(Object.hasOwn(scenarios,e.target.value)){mode=e.target.value;seek(0);}};
$("back").onclick=()=>seek(current-1);
$("forward").onclick=()=>seek(current+1);
$("reset").onclick=()=>seek(0);
$("time").oninput=e=>seek(Number(e.target.value));
window.addEventListener("resize",render);
render();
