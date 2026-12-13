"use strict";
const $=id=>document.getElementById(id);
const scenarios=JSON.parse($("data").textContent);
const decisionAt=scenarios.decisionAt, options=scenarios.responses;
let mode="eclipse",current=0,timer=null,choice=null,wasWaiting=false;
const response=()=>mode==="fault"&&choice?options[choice]:null;
const run=()=>response()?.samples??scenarios[mode].samples;
const abortTime=()=>response()?.abortAt;
const decisionIndex=()=>run().findIndex(r=>r.time_s===decisionAt);
const waiting=()=>mode==="fault"&&!choice&&current===decisionIndex();
function lastFrame(){
 if(mode==="fault"&&!choice)return decisionIndex();
 const found=run().findIndex(r=>r.time_s===abortTime());
 return found<0?run().length-1:found;
}
const timeLabel=s=>s<60?s+" s":Math.floor(s/60)+":"+String(s%60).padStart(2,"0");
const faultAt=cases=>cases.find(r=>!r.in_eclipse&&r.solar_w<r.load_w)?.time_s;
function history(rows,n){
 const entries=[];
 let alerted=false;
 const selected=response();
 for(let i=0;i<=n;i++){
   const a=rows[i],b=rows[i-1];
   if(!b)entries.push([a.time_s,"Event",a.in_eclipse?"Replay starts in Earth’s shadow.":"Replay starts in sunlight."]);
   else if(a.in_eclipse!==b.in_eclipse)entries.push([a.time_s,"Event",a.in_eclipse?"Entered eclipse. Solar output is zero in shadow.":a.solar_w<a.load_w?"Returned to sunlight. The faulty array only supplies "+a.solar_w+" W.":"Returned to sunlight. Solar power is back."]);
   if(!a.in_eclipse&&a.solar_w<a.load_w&&!alerted){
     entries.push([a.time_s,"Event","Solar array output fell to "+a.solar_w+" W in sunlight."]);
     entries.push([a.time_s,"ORION alert","Low solar output while sunlit."]);
     alerted=true;
   }
   if(selected&&a.time_s===decisionAt)entries.push([a.time_s,"Command",selected.event]);
   if(selected?.effectAt===a.time_s)entries.push([a.time_s,"Result",selected.effect]);
   if(b&&a.battery_pct===0&&b.battery_pct>0)
     entries.push([a.time_s,"Mission aborted","Battery depleted. Spacecraft power lost."]);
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
 const marks=[0,1800,3600,5400,6300];
 const ticksX=marks.map(n=>`<text x="${x(n)}" y="133" text-anchor="middle">${n/60+"m"}</text>`).join("");
 const alarm=faultAt(rows), step=rows[current];
 const faultMarker=alarm===undefined?"":`<path class="marker" d="M${x(alarm)} 17V${b}"/><text class="faultlabel" x="${x(alarm)}" y="13" text-anchor="middle">Fault · ${timeLabel(alarm)}</text>`;
 const stopAt=abortTime();
 const abortMarker=stopAt===undefined||stopAt===null?"":`<path class="abort-line" d="M${x(stopAt)} 17V${b}"/><text class="abort-label" x="${x(stopAt)}" y="13" text-anchor="middle">Abort</text>`;
 target.innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${id} chart through ${timeLabel(step.time_s)}, unit ${unit}">${ticksY}${ticksX}${faultMarker}${abortMarker}
 <path class="cursor" d="M${x(step.time_s)} 24V${b}"/>
 ${nominal?`<path class="trace nom" d="${path(nominal)}"/><circle cx="${x(step.time_s)}" cy="${y(nominal[current][key])}" r="5" fill="#81e7ee"/>`:""}
 <path class="trace ${nominal?"run":"nom"}" d="${path(rows)}"/><circle cx="${x(step.time_s)}" cy="${y(step[key])}" r="4" fill="${nominal?"#ffb977":"#81e7ee"}"/></svg>`;
}
function showScene(row,aborted){
 const theta=(row.orbit_phase_pct/100*360+63)*Math.PI/180;
 $("craft").style.transform=`translate(${260+150*Math.cos(theta)}px,${126+57*Math.sin(theta)}px)`;
 const net=row.solar_w-row.load_w;
 const recovered=response()&&["reset","backup"].includes(choice)&&row.time_s>=response().effectAt;
 const state=aborted?"aborted":row.in_eclipse?"eclipse":net<0?"degraded":"generating";
 $("craft").dataset.power=state;$("scene-status").dataset.power=state;
 $("scene-status").textContent=aborted?"Spacecraft offline":row.in_eclipse?"In eclipse · expected":net<0?"Sunlit · solar fault":recovered?(choice==="backup"?"Sunlit · on backup power":"Sunlit · array restored"):"Sunlit · normal";
 $("scene-clock").textContent="T+"+timeLabel(row.time_s);
 $("scene-solar").textContent=row.solar_w+" W";
 $("scene-battery").textContent=row.battery_pct.toFixed(2)+"%";
 $("battery-meter").value=row.battery_pct;
 $("battery-flow").textContent=row.battery_pct===0&&net<0?"Depleted · "+(-net)+" W shortfall":net>0?(row.battery_pct>=100?"Full · surplus power":`Charging · +${net} W`):net<0?`Powering systems · ${-net} W out`:"Holding steady";
 $("scene-load").textContent=row.load_w+" W";
 $("abort-banner").hidden=!aborted;
 if(aborted)$("abort-detail").textContent="T+"+timeLabel(row.time_s)+" · "+response().result+" Replay stopped at the last reported position.";
 const completed=mode==="fault"&&recovered&&!aborted&&current===run().length-1;
 $("success-banner").hidden=!completed;
 if(completed)$("success-detail").textContent=response().result+" Battery at mission end: "+row.battery_pct.toFixed(2)+"%.";
}
function render(){
 const rows=run(), end=lastFrame(), row=rows[current], nominal=scenarios[mode].nominal;
 const aborted=row.time_s===abortTime();
 $("time").max=end;$("time").value=current;
 $("time").setAttribute("aria-valuetext","T + "+timeLabel(row.time_s));
 $("clock").textContent="T+"+timeLabel(row.time_s)+" / "+timeLabel(rows.at(-1).time_s)+(aborted?" · Aborted":"");
 $("back").disabled=current===0;$("forward").disabled=current===end;
 $("play").disabled=aborted||waiting();
 $("play").textContent=aborted?"Stopped":waiting()?"Awaiting response":timer?"Pause":current===end?"Replay":"Play";
 $("scenario-info").textContent=mode==="eclipse"?"A compressed replay of a 95-minute toy orbit plus 10 minutes back in sunlight. Shares the exact clock and chart scales with Fault mode.":"Same 105-minute timeline. At T+12:00 the array fails, the replay pauses, and you take over. The healthy baseline shows the same orbit without the fault.";
 document.querySelectorAll(".baseline").forEach(e=>e.hidden=!nominal);
 $("solar-label").textContent=nominal?"Fault run":"Normal orbit";
 $("decision-panel").hidden=!waiting();
 $("response-panel").hidden=!response()||row.time_s<decisionAt;
 if(response())$("response-note").textContent="Response: "+response().label+".";
 if(waiting()&&!wasWaiting)$("decision-title").focus();
 wasWaiting=waiting();
 $("solar-run").textContent=row.solar_w+" W";
 $("battery-run").textContent=row.battery_pct.toFixed(3)+"%";
 if(nominal){$("solar-nom").textContent=nominal[current].solar_w+" W";$("battery-nom").textContent=nominal[current].battery_pct.toFixed(3)+"%";}
 const entries=history(rows,current), alert=entries.some(x=>x[1]==="ORION alert");
 const note=$("event-note");
 const repaired=response()&&["reset","backup"].includes(choice)&&row.time_s>=response().effectAt;
 note.dataset.fault=!!(alert&&!repaired);
 const summary=waiting()?"Replay paused. Choose a response to continue.":aborted?"Mission ended when spacecraft power was lost.":repaired?"Solar power was restored. The initial alert remains in the log.":alert?(row.in_eclipse?"In eclipse. Earlier solar fault remains on record; no new solar alert in shadow.":"Alert: low solar power in sunlight."):row.in_eclipse?"No fault alert: zero solar power is expected in eclipse.":"No unexpected power loss.";
 if(note.textContent!==summary)note.textContent=summary;
 const log=$("mission-log");
 log.replaceChildren(...entries.map(([s,label,detail])=>{
   const li=document.createElement("li"), kind=document.createElement("strong");
   kind.textContent="T+"+timeLabel(s)+" · "+label+": ";
   li.append(kind,detail);return li;
 }));
 showScene(row,aborted);
 chart("solar","solar_w",[0,60,120],"watts");
 chart("battery","battery_pct",[0,25,50,75,100],"percent");
}
function stop(){if(timer!==null){clearInterval(timer);timer=null;}}
function seek(value){stop();current=Math.min(lastFrame(),Math.max(0,value));render();}
function start(){
 if(run()[current].time_s===abortTime()||waiting())return;
 if(current===lastFrame())current=0;
 timer=setInterval(()=>{current++;if(current>=lastFrame())stop();render();},700);
 render();
}
function reset(){stop();choice=null;seek(0);}
$("play").onclick=()=>{if(timer!==null){stop();render();return;}start();};
for(const [key,opt] of Object.entries(options)){
 const button=document.createElement("button"), title=document.createElement("strong"), hint=document.createElement("span");
 button.type="button"; button.dataset.response=key;
 title.textContent=opt.label;hint.textContent=opt.hint;button.append(title,hint);
 button.addEventListener("click",()=>{
   if(!waiting())return;
   choice=key;start();$("play").focus({preventScroll:true});
 });
 $("decision-actions").append(button);
}
$("mode").onchange=e=>{if(["eclipse","fault"].includes(e.target.value)){mode=e.target.value;seek(current);}};
$("back").onclick=()=>seek(current-1);
$("forward").onclick=()=>seek(current+1);
$("reset").onclick=reset;
$("try-again").onclick=()=>{choice=null;seek(decisionIndex());};
$("time").oninput=e=>seek(Number(e.target.value));
window.addEventListener("resize",render);
render();
