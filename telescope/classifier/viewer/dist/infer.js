(function(g){
"use strict";
function infer(input,w){
 if(input.length!==5120 || w.length!==4) throw Error("Expected five normalized 32 × 32 bands.");
 const [f,b,h,o]=w;
 const pooled=new Float64Array(588);
 for(let y=0;y<14;y++)for(let x=0;x<14;x++){
   const offset=((y>>1)*7+(x>>1))*12;
   for(let c=0;c<12;c++){
     let v=b[c], k=0;
     for(let band=0;band<5;band++)for(let dy=0;dy<5;dy++){
       const start=band*1024+(2*y+dy)*32+2*x;
       for(let dx=0;dx<5;dx++,k++)v+=input[start+dx]*f[k*12+c];
     }
     pooled[offset+c]+=Math.max(0,v)*0.25;
   }
 }
 let a=o[0], d=o[1];
 for(let i=0;i<pooled.length;i++){a+=pooled[i]*h[2*i];d+=pooled[i]*h[2*i+1];}
 const galaxy=1/(1+Math.exp(d-a));return [galaxy,1-galaxy];
}
function decode(value){
 const s=atob(value), bytes=Uint8Array.from(s,c=>c.charCodeAt(0)), view=new DataView(bytes.buffer);
 return Float32Array.from({length:bytes.length/4},(_,i)=>view.getFloat32(4*i,true));
}
g.ORION={infer,decode};
})(globalThis);
