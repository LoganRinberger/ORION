const {test}=require('node:test');
const a=require('node:assert/strict'), fs=require('node:fs'),vm=require('node:vm'), path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'bridge-router.js'),'utf8');
test('latest upload is relayed to the right frame; other sources fail closed',()=>{
 const seen=[], events={};
 const fake=tag=>({postMessage:(data,origin)=>seen.push({tag,data,origin})});
 const ob=fake('observation'), id=fake('identifier'), kind='orion-fits-v1', origin='https://orion.example';
 vm.runInNewContext(source,{
  location:{origin},
  document:{querySelector:s=>({contentWindow:s.includes('observation')?ob:id}),getElementById:tag=>({click:()=>seen.push({tag})})},
  window:{addEventListener:(n,f)=>events[n]=f},
 });
 const msg=(s,t,extra={},which=origin)=>events.message({origin:which,source:s,data:{kind,type:t,...extra}});
 msg(ob,'publish',{state:{filename:'x.fits'}},'https://other.example');
 msg({},'publish',{state:{filename:'x.fits'}});
 msg(id,'select',{id:'<x>'});
 a.equal(seen.length,0);
 msg(ob,'publish',{state:{filename:'x.fits'}});
 a.equal(seen[0].tag,'observation');
 a.equal(seen[1].data.state.filename,'x.fits');
 msg(ob,'open');
 a.equal(seen.at(-2).tag,'tab-classifier');
 a.equal(seen.at(-1).data.open,true);
 msg(id,'ready');
 a.equal(seen.at(-1).data.state.filename,'x.fits');
 msg(id,'select',{id:'UP-017'});
 a.equal(seen.at(-1).tag,'observation');
 a.equal(seen.at(-1).data.id,'UP-017');
 msg(id,'back');
 a.equal(seen.at(-1).tag,'tab-observation');
});
