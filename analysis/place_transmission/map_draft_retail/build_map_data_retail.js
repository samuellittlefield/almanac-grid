const fs=require('fs'), path=require('path');
const [,,npmDir,buildDir]=process.argv;
const topo=require(path.join(npmDir,'topojson-client-3.1.0/package/dist/topojson-client.js'));
const us=JSON.parse(fs.readFileSync(path.join(npmDir,'us-atlas-3.0.1/package/states-10m.json')));
const keepSt={'04':'AZ','32':'NV','35':'NM','49':'UT','06':'CA','08':'CO','48':'TX','16':'ID','41':'OR','56':'WY','40':'OK','20':'KS','31':'NE'};
const states=topo.feature(us,us.objects.states).features.filter(f=>keepSt[f.id]).map(f=>({type:'Feature',properties:{abbr:keepSt[f.id],focus:['04','32','35','49'].includes(f.id)},geometry:f.geometry}));
const ba=JSON.parse(fs.readFileSync(path.join(buildDir,'retail.geojson')));
const ent=JSON.parse(fs.readFileSync(path.join(buildDir,'entity.json')));
// rewind for d3: exterior clockwise (negative planar area), holes ccw
const area=r=>{let s=0;for(let i=0;i<r.length-1;i++)s+=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];return s/2};
const rw=(r,cw)=>{const a=area(r);return (cw?a>0:a<0)?r.slice().reverse():r};
ba.features.forEach(f=>{f.geometry.coordinates=f.geometry.coordinates.map(p=>p.map((r,i)=>rw(r,i===0)))});
// provider metadata
const sum=(...k)=>{const o={gw:0,ia:0,solar:0,n:0,states:{}};k.forEach(e=>{const x=ent[e];if(!x)return;['gw','ia','solar','n'].forEach(q=>o[q]+=x[q]);for(const s in x.states)o.states[s]=(o.states[s]||0)+x.states[s]});['gw','ia','solar'].forEach(q=>o[q]=Math.round(o[q]*10)/10);for(const s in o.states)o.states[s]=Math.round(o.states[s]*10)/10;return o};
const P={
 803:  {short:'APS',  name:'Arizona Public Service', plan:'westconnect', market:'marketsplus', marketNote:'Markets+ (SPP), planned for 2027', baaja:'region', q:sum('APS')},
 24211:{short:'TEP',  name:'Tucson Electric Power', plan:'westconnect', market:'marketsplus', marketNote:'Markets+ (SPP), planned for 2027', baaja:'region', q:sum('TEP')},
 15473:{short:'PNM',  name:'Public Service Co. of New Mexico', plan:'westconnect', market:'edam', marketNote:'EDAM (CAISO), joining 2027', baaja:'region', q:sum('PNM','TSGT')},
 5701: {short:'EPE',  name:'El Paso Electric', plan:'westconnect', market:'none', marketNote:'No day-ahead market commitment found', baaja:'region', q:sum('EPE')},
 15466:{short:'PSCo', name:'Public Service Co. of Colorado (Xcel)', plan:'westconnect', market:'none', marketNote:'Not analyzed', baaja:'region', q:null, context:true},
 13407:{short:'NV Energy', name:'NV Energy', plan:'northerngrid', market:'edam', marketNote:'EDAM (CAISO), joining 2028', baaja:'region', q:sum('NVE')},
 14379:{short:'PacifiCorp', name:'PacifiCorp', plan:'northerngrid', market:'edam', marketNote:'EDAM (CAISO), live since May 1, 2026', baaja:'region', q:sum('PacifiCorp')},
 14378:{short:'PacifiCorp West', name:'PacifiCorp (Pacific Power)', plan:'northerngrid', market:'edam', marketNote:'EDAM (CAISO), live since May 1, 2026', baaja:'region', q:null, context:true},
 9191: {short:'Idaho Power', name:'Idaho Power', plan:'northerngrid', market:'none', marketNote:'Evaluating EDAM', baaja:'region', q:sum('IP'), context:true},
 2775: {short:'CAISO', name:'California ISO', plan:'operator', market:'edam', marketNote:'Runs EDAM', baaja:'region', q:sum('CAISO')},
 59504:{short:'SPP',  name:'Southwest Power Pool', plan:'operator', market:'spprto', marketNote:'Full RTO market', baaja:'region', q:sum('SPP')},
 28503:{short:'WAPA Rocky Mtn', name:'WAPA Rocky Mountain Region', plan:'operator', market:'spprto', marketNote:'Joined SPP RTO April 1, 2026', baaja:'region', q:null, context:true, note:'Planning moved into SPP with its April 2026 RTO entry.'},
 25471:{short:'WAPA DSW', name:'WAPA Desert Southwest Region', plan:'federal', market:'none', marketNote:'No day-ahead market commitment found', baaja:'covered', q:sum('WAPA-DSW','WAPA-MPP')},
 16572:{short:'SRP',  name:'Salt River Project', plan:'exempt', market:'marketsplus', marketNote:'Announced plans to join Markets+ (2024)', baaja:'exempt', q:sum('SRP','SRP_ANPP','SRP_PV-PC')},
 11208:{short:'LADWP',name:'Los Angeles Dept. of Water and Power', plan:'exempt', market:'edam', marketNote:'EDAM (CAISO), joining 2027', baaja:'exempt', q:sum('LADWP')},
 9216: {short:'IID',  name:'Imperial Irrigation District', plan:'exempt', market:'edam', marketNote:'EDAM (CAISO), joining 2028', baaja:'exempt', q:null, context:true},
};
const CODE={AZPS:803,SRP:16572,TEPC:24211,WALC:25471,PNM:15473,EPE:5701,NEVP:13407,PACE:14379,PACW:14379,LDWP:11208,CISO:2775,SWPP:59504,WACM:28503,PSCO:15466,IPCO:9191,IID:9216};
const providers={};for(const k in P)providers[k]={id:+k,...P[k]};
const areas=ba.features.map(f=>{const p=f.properties;return {type:'Feature',properties:{ba:CODE[p.ca]||null,ca:p.ca,util:p.name,utype:p.type},geometry:f.geometry}});
const ar=f=>f.geometry.coordinates.reduce((s,p)=>s+Math.abs(area(p[0])),0);
areas.sort((a,b)=>ar(b)-ar(a));
const unmapped={'Navajo-Crystal':ent['N-C'].gw};
fs.writeFileSync(path.join(buildDir,'data.json'),JSON.stringify({states,areas,providers,unmapped}));
console.log(fs.statSync(path.join(buildDir,'data.json')).size, areas.length, areas.filter(a=>!a.properties.ba).map(a=>a.properties.ca).join(','));
