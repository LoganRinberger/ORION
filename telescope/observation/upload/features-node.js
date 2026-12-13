"use strict";
require('./upload-core.js');
const fs=require('node:fs'), [fits, catalog]=process.argv.slice(2);
const b=fs.readFileSync(fits), core=globalThis.ORIONUpload;
const img=core.parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));
const sky=core.detect(img,core.stats(img.frame)), refs=JSON.parse(fs.readFileSync(catalog,'utf8'));
const candidates=refs.map(r=>sky.map((d,i)=>Math.hypot(d.x-r.x,d.y-r.y)<=3?i:-1).filter(i=>i>=0));
const used=new Map();for(const a of candidates)for(const k of a)used.set(k,(used.get(k)??0)+1);
const rows=refs.map((r,j)=>{
 const a=candidates[j];
 const d=a.length===1&&used.get(a[0])===1?sky[a[0]]:null;
 const f=d?core.features(img,d.x,d.y):null;
 return {...r,features:f,status:f?'eligible':d?'crop rejected':a.length?'not unique':'not detected'};
});
console.log(JSON.stringify({detections:sky.length,rows}));
