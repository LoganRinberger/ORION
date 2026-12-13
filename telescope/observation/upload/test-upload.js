const {test}=require('node:test');
const a=require('node:assert/strict'),fs=require('node:fs'),zlib=require('node:zlib');
require('./upload-core.js');
require('./upload-model.js');
const core=globalThis.ORIONUpload;
const read=(path)=> {const b=fs.readFileSync(path);return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);};
const card=(key,value)=> (key.padEnd(8)+'= '+value).padEnd(80);
function fixture(){
 let h=[card('SIMPLE','T'),card('BITPIX','16'),card('NAXIS','2'),card('NAXIS1','16'),
   card('NAXIS2','16'),card('BSCALE','2.0D+00'),card('BZERO','100'),card('BLANK','-999'),'END'.padEnd(80)].join('').padEnd(2880);
 const bytes=new ArrayBuffer(5760),data=new DataView(bytes);
 new Uint8Array(bytes).set(Buffer.from(h));
 data.setInt16(2880,-999,false);
 for(let y=7;y<10;y++)for(let x=7;x<10;x++)data.setInt16(2880+(y*16+x)*2,20,false);
 return bytes;
}
test('2-D scaled integer FITS with blank pixels detects a source but does not classify',()=>{
 const img=core.parse(fixture());a.equal(img.w,16);a.equal(img.frame[0],NaN);a.equal(img.frame[1],100);
 const d=core.detect(img,core.stats(img.frame));a.equal(d.length,1);a.equal(d[0].area,9);
 a.equal(core.features(img,8,8),null);
});
test('rejects truncated or non-FITS data',()=>{
 a.throws(()=>core.parse(fixture().slice(0,2890)),/truncated/);
 a.throws(()=>core.parse(new ArrayBuffer(100)),/SIMPLE/);
});
test('redshift calculations do not assign distance to blueshift',()=>{
 a.equal(core.cosmology(-.02),null);const q=core.cosmology(6850/6563-1);
 a.ok(Math.abs(q.mpc-185.44)<2&&Math.abs(q.gyr-.593)<.01,JSON.stringify(q));
});
test('real FITS sample produces supported finite crops and model scores',()=>{
 if(!fs.existsSync('upload-example.fits'))return;
 const img=core.parse(read('upload-example.fits'));a.ok(img.cube);
 const d=core.detect(img,core.stats(img.frame));a.ok(d.length>0);a.equal(core.features(img,0,0),null);
 const scores=d.map(s=>core.classify(core.features(img,s.x,s.y),globalThis.ORION_UPLOAD_MODEL)).filter(Boolean);
 a.ok(scores.length>0&&scores.every(s=>Number.isFinite(s.score)&&s.score>=.5&&s.score<=1));
});
test('local background subtraction finds the compact source despite a gradient',()=>{
 const w=80,h=80, frame=Float32Array.from({length:w*h},(_,i)=>(i%w)*10+Math.floor(i/w));
 for(let y=38;y<=42;y++)for(let x=38;x<=42;x++)frame[y*w+x]+=80;
 const work=core.removeLocalBackground({frame,w,h});
 const d=core.detect(work,core.stats(work.frame));
 a.ok(d.some(r=>Math.hypot(r.x-40,r.y-40)<1));
});
