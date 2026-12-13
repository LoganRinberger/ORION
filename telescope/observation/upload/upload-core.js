((root)=>{
'use strict';
const limit=64*1024*1024, bands='ugriz';
function headerValue(s){
 const trimmed=s.trim();
 if (trimmed[0]==="'") return (trimmed.match(/^'((?:[^']|'')*)'/)?.[1]??'').replace(/''/g,"'").trim();
 const t=trimmed.split('/')[0].trim();
 if(t==='T'||t==='F')return t==='T';
 return Number(t.replace(/D/i,'E'));
}
function parse(bytes){
 if(bytes.byteLength>limit)throw Error('FITS exceeds the 64 MiB uncompressed limit.');
 const view=new DataView(bytes), raw=new Uint8Array(bytes);
 const dec=new TextDecoder('ascii');
 if(dec.decode(raw.subarray(0,8))!=='SIMPLE  ')throw Error('Not a standard FITS file (missing SIMPLE header).');
 let clipped=false;
 for(let offset=0;offset+2880<=raw.length;){
   const cards={};let pos=offset, end=false;
   for(;pos+80<=raw.length && pos-offset<2*1024*1024;pos+=80){
     const line=dec.decode(raw.subarray(pos,pos+80)), key=line.slice(0,8).trim();
     if(key==='END'){end=true;pos+=80;break;}
     if(line[8]==='=')cards[key]=headerValue(line.slice(10));
   }
   if(!end)throw Error('FITS header is incomplete.');
   const start=offset+Math.ceil((pos-offset)/2880)*2880;
   const bits=cards.BITPIX, n=cards.NAXIS;
   if(![-64,-32,8,16,32,64].includes(bits)||!Number.isInteger(n)||n<0||n>9)throw Error('Unsupported FITS header.');
   const sizes=Array.from({length:n},(_,i)=>cards['NAXIS'+(i+1)]);
   if(sizes.some(d=>!Number.isInteger(d)||d<0))throw Error('Invalid image axes.');
   const pcount=cards.PCOUNT??0,gcount=cards.GCOUNT??1;
   if(!Number.isInteger(pcount)||pcount<0||!Number.isInteger(gcount)||gcount<1||cards.GROUPS)throw Error('Unsupported FITS structure.');
   const length=sizes.reduce((a,b)=>a*b,n?1:0);
   const stride=Math.abs(bits)/8, need=stride*(length+pcount)*gcount;
   if(!Number.isSafeInteger(need)||start+need>raw.length)throw Error('FITS data is truncated.');
   const image=!cards.XTENSION||cards.XTENSION==='IMAGE';
   const [w,h,d]=sizes;
   if(cards.ZIMAGE||image&&n>2)clipped=true;
   const cube=n===3&&d===5&&Array.from({length:5},(_,i)=>String(cards['BAND'+(i+1)]??'').toLowerCase()).join('')===bands
      &&String(cards.BUNIT).toLowerCase()==='nanomaggy';
   if(image&&(n===2||cube)&&w>0&&h>0){
     if(bits===64||w*h>4200000||length>16500000)throw Error('Unsupported BITPIX=64 or image too large for this viewer.');
     const get={8:'getUint8',16:'getInt16',32:'getInt32','-32':'getFloat32','-64':'getFloat64'}[bits];
     const scale=cards.BSCALE??1,zero=cards.BZERO??0,pixels=new Float32Array(length);
     if(!Number.isFinite(scale)||!Number.isFinite(zero))throw Error('Invalid FITS pixel scaling.');
     for(let j=0;j<length;j++){
       const x=view[get](start+j*stride,false);
       pixels[j]=bits>0&&x===cards.BLANK?NaN:x*scale+zero;
     }
     return {w,h,cube,cards,pixels,frame:pixels.subarray(cube?2*w*h:0,(cube?3:1)*w*h)};
   }
   offset=start+Math.ceil(need/2880)*2880;
 }
 throw Error(clipped?'No supported image: re-export an uncompressed 2-D image or aligned SDSS ugriz cube.':'No supported 2-D image HDU found. Spectral tables are not images.');
}
function q(xs,p){const a=p*(xs.length-1),i=Math.floor(a);return xs[i]+(xs[Math.ceil(a)]-xs[i])*(a-i);}
function stats(frame){
 const s=[], stride=Math.max(1,Math.floor(frame.length/64000));
 for(let i=0;i<frame.length;i+=stride)if(Number.isFinite(frame[i]))s.push(frame[i]);
 if(s.length<10)throw Error('Not enough finite image pixels.');
 s.sort((a,b)=>a-b);
 const mid=q(s,.5), noise=Math.max((q(s,.75)-q(s,.25))/1.349,Math.abs(mid)*1e-7,1e-10);
 return {mid,noise,lo:q(s,.10),hi:Math.max(q(s,.999),mid+5*noise)};
}
// A local background for single-band images with bright gradients and nebulosity.
function removeLocalBackground(img){
 const {frame,w,h}=img, radius=12, sums=new Float32Array(frame.length), counts=new Uint8Array(frame.length);
 for(let y=0;y<h;y++){
   let sum=0,num=0;
   for(let x=-radius;x<w;x++){
     const enter=x+radius, leave=x-radius-1, index=y*w+x;
     if(enter<w&&Number.isFinite(frame[y*w+enter])){sum+=frame[y*w+enter];num++;}
     if(leave>=0&&Number.isFinite(frame[y*w+leave])){sum-=frame[y*w+leave];num--;}
     if(x>=0){sums[index]=sum;counts[index]=num;}
   }
 }
 const residual=new Float32Array(frame.length);
 for(let x=0;x<w;x++){
   let sum=0,num=0;
   for(let y=-radius;y<h;y++){
     const enter=y+radius,leave=y-radius-1,i=y*w+x;
     if(enter<h){sum+=sums[enter*w+x];num+=counts[enter*w+x];}
     if(leave>=0){sum-=sums[leave*w+x];num-=counts[leave*w+x];}
     if(y>=0)residual[i]=num?frame[i]-sum/num:NaN;
   }
 }
 return {...img,frame:residual};
}
function detect(img, bg, sigma=5){
 const {frame,w,h}=img, cut=bg.mid+sigma*bg.noise, each=new Uint8Array(frame.length), queue=new Int32Array(frame.length), found=[];
 for(let i=0;i<frame.length;i++){
   if(each[i]||!(frame[i]>cut)||!Number.isFinite(frame[i]))continue;
   let end=1, a=0,sx=0,sy=0,peak=-Infinity,sxx=0,syy=0; queue[0]=i; each[i]=1;
   for(let j=0;j<end;j++){
     const k=queue[j],x=k%w,y=(k-x)/w,p=frame[k]-bg.mid;
     a+=p;sx+=p*x;sy+=p*y;sxx+=p*x*x;syy+=p*y*y;peak=Math.max(peak,p);
     const nearby=[x?k-1:-1,x<w-1?k+1:-1,y?k-w:-1,y<h-1?k+w:-1];
     for(const m of nearby)if(m>=0&&!each[m]&&frame[m]>cut&&Number.isFinite(frame[m])){each[m]=1;queue[end++]=m;}
   }
   if(end<5)continue;
   const x=sx/a,y=sy/a,r=Math.sqrt(Math.max(0,(sxx+syy)/a-x*x-y*y));
   found.push({x,y,r,area:end,flux:a,peak,snr:peak/bg.noise});
 }
 found.sort((a,b)=>b.flux-a.flux);
 return found;
}
function features(img,x,y){
 if(!img.cube)return null;
 const {w,h,pixels}=img, ix=Math.round(x), iy=Math.round(y), plane=w*h;
 if(ix<24||iy<24||ix>w-24||iy>h-24)return null;
 const flux=[],out=[];
 for(let b=0;b<5;b++){
   const edge=[];
   for(let dy=-24;dy<24;dy++)for(let dx=-24;dx<24;dx++){
     const p=pixels[b*plane+(iy+dy)*w+ix+dx];
     if(!Number.isFinite(p))return null;
     if(dy===-24||dy===23||dx===-24||dx===23)edge.push(p);
   }
   edge.sort((a,b)=>a-b);const base=q(edge,.5), noise=Math.max((q(edge,.75)-q(edge,.25))/1.349,1e-8);
   let inner=0,outer=0,area=0,moment=0,peak=0;
   for(let dy=-10;dy<=10;dy++)for(let dx=-10;dx<=10;dx++){
     const rad=dx*dx+dy*dy;if(rad>100)continue;
     const val=pixels[b*plane+(iy+dy)*w+ix+dx]-base;
     if(rad<=9)inner+=val;
     outer+=val;area++;
     if(val>2*noise){moment+=val*rad;peak+=val;}
   }
   flux.push(outer);
   if(b===2){if(outer<=5*Math.sqrt(area)*noise||peak<=0)return null;
      out.push(Math.max(-2,Math.min(2,inner/outer)),Math.log1p(moment/peak));}
 }
 const norm=Math.max(1e-6,Math.abs(flux[2]));
 return out.concat([0,1,3,4].map(i=>Math.asinh(Math.max(-50,Math.min(50,flux[i]/norm)))));
}
function classify(f,m){
 if(!f||!m||f.length!==m.mean.length)return null;
 const z=m.bias+f.reduce((v,x,i)=>v+(x-m.mean[i])/m.scale[i]*m.weight[i],0), g=1/(1+Math.exp(-z));
 const score=Math.max(g,1-g);
 return {guess:score<m.cutoff?'Unsure':g>=.5?'Galaxy':'Star',score,galaxy:g};
}
function cosmology(z){
 if(!Number.isFinite(z)||z<=0||z>10)return null;
 const f=(x)=>1/Math.sqrt(.3*(1+x)**3+.7);
 function integrate(fn){const step=z/512;let a=fn(0)+fn(z);
   for(let i=1;i<512;i++)a+=(i%2?4:2)*fn(i*step);
   return a*step/3;
 }
 return {mpc:299792.458/70*integrate(f),gyr:977.7922216807892/70*integrate(x=>f(x)/(1+x))};
}
root.ORIONUpload={parse,stats,detect,features,classify,cosmology,removeLocalBackground,limit};
})(globalThis);
