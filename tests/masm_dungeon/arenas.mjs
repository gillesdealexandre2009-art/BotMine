import { melhorPlano, aplicarFormas } from "../../addon/vulpus_bp/scripts/sistemas/masm_plano.js";
import { prepararGradeGen, C } from "../../addon/vulpus_bp/scripts/sistemas/masm_grade.js";
import { arena, ARENAS } from "../../addon/vulpus_bp/scripts/sistemas/masm_arenas.js";
import { hash3 } from "../../addon/vulpus_bp/scripts/sistemas/obras_masmorra_pal.js";
import { criarRng } from "../../addon/vulpus_bp/scripts/sistemas/obras_ruido.js";
import fs from "fs";
const MAT={pilar:"minecraft:mangrove_log",muro:"minecraft:mud_brick_wall",escada:"minecraft:mud_brick_stairs",laje:"minecraft:mud_brick_slab",borda:"minecraft:moss_block",luz:"minecraft:lantern",entulho:"minecraft:mossy_cobblestone"};
const CFG=[{N:120,salas:9},{N:130,salas:11},{N:140,salas:13},{N:150,salas:15},{N:170,salas:17},{N:190,salas:19}];
const AR="minecraft:air";
function construir(plano,grade,semente){
  const N=plano.N, blocos=new Map(), ocupado=new Set();
  const ix=(x,z)=>z*N+x, dentro=(x,z)=>x>=0&&z>=0&&x<N&&z<N;
  const key=(x,k,z)=>`${x},${k},${z}`;
  const c={
    N, rng:criarRng(semente),
    cel:(x,z)=>dentro(x,z)?grade.tipo[ix(x,z)]:0,
    salaDe:(x,z)=>dentro(x,z)?grade.sala[ix(x,z)]:0,
    dwDe:(x,z)=>dentro(x,z)?grade.dw[ix(x,z)]:0,
    altDe:(x,z)=>dentro(x,z)?grade.alt[ix(x,z)]:0,
    tetoK:(x,z)=>{const t=grade.tipo[ix(x,z)],a=grade.alt[ix(x,z)],d=grade.dw[ix(x,z)];return t===C.SALA? a-Math.max(0,2-(d-1)):4;},
    hash:(a,b,cc)=>hash3(a,b,cc),
    set:(x,k,z,id)=>{ if(dentro(x,z)) ocupado.add(ix(x,z)); blocos.set(key(x,k,z),id); },
    bruto:(x,k,z,id)=>blocos.set(key(x,k,z),id),
    fill:(x1,k1,z1,x2,k2,z2,id)=>{for(let z=Math.min(z1,z2);z<=Math.max(z1,z2);z++)for(let x=Math.min(x1,x2);x<=Math.max(x1,x2);x++)for(let k=Math.min(k1,k2);k<=Math.max(k1,k2);k++){ if(dentro(x,z)) ocupado.add(ix(x,z)); blocos.set(key(x,k,z),id);} },
    bloco:(x,k,z)=>blocos.get(key(x,k,z)),
    dirEscada:(dx,dz)=>(dx>0?0:dx<0?1:dz>0?2:3),
  };
  return {c,blocos,ocupado,key};
}
const leve=(id)=>!id||/lantern/.test(id);
let total=0, falhas=0, porTipo={};
const amostras=[];
for (let a=0;a<6;a++){
  for (let sem=1; sem<=12; sem++){
    const o={N:CFG[a].N,salas:CFG[a].salas,semente:sem*7919+a*31};
    const plano=melhorPlano(o);
    aplicarFormas(plano,(s)=> (s.w*s.h>150? (sem%3===0?"oval":"ret"):"ret"));
    const g=prepararGradeGen(plano,{semente:o.semente,alturaCorredor:5}); let r; do{r=g.next();}while(!r.done); const grade=r.value;
    for (const s of plano.salas){
      if (s.papel!=="combate") continue;
      for (const tipo of ARENAS){
        const m=construir(plano,grade,o.semente+s.id);
        arena(m.c,s,MAT,tipo);
        total++;
        // passável?
        const N=plano.N;
        const bloq=(x,z)=>{ const b1=m.blocos.get(m.key(x,1,z)), b2=m.blocos.get(m.key(x,2,z)); return !leve(b1)||!leve(b2); };
        // portas: células PORTA ou CORR vizinhas de células da sala
        const doors=[]; const sala=new Set();
        for(let z=s.z-1;z<=s.z+s.h;z++)for(let x=s.x-1;x<=s.x+s.w;x++){
          if (m.c.salaDe(x,z)===s.id && m.c.cel(x,z)===C.SALA) sala.add(`${x},${z}`);
        }
        for(const k of sala){ const [x,z]=k.split(",").map(Number); for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){ const t=m.c.cel(x+dx,z+dz); if(t===C.PORTA) doors.push([x,z]); } }
        if (doors.length<2){ continue; }
        // componentes conexos das células andáveis da sala: a arena não pode criar bolsões fechados (nem isolar uma porta)
        const comps=(bloqueia)=>{ const vis=new Set(); const lista=[]; for(const k of sala){ if(vis.has(k)) continue; const [x0,z0]=k.split(",").map(Number); if(bloqueia&&bloq(x0,z0)) continue; const comp=[]; const q=[[x0,z0]]; vis.add(k); for(let i=0;i<q.length;i++){ const [x,z]=q[i]; comp.push(`${x},${z}`); for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,nz=z+dz,kk=`${nx},${nz}`; if(vis.has(kk)||!sala.has(kk)||(bloqueia&&bloq(nx,nz))) continue; vis.add(kk); q.push([nx,nz]); } } lista.push(comp);} return lista; };
        const cBase=comps(false), cArena=comps(true);
        const baseMain=new Set(cBase.sort((p,q)=>q.length-p.length)[0]);
        const cs=cArena.sort((p,q)=>q.length-p.length);
        const principal=new Set(cs[0]);
        // bolsão = componente andável fora da principal que antes fazia parte do principal
        const isolados=cs.slice(1).filter(c=>c.some(k=>baseMain.has(k))).reduce((n,c)=>n+c.length,0);
        const portasIsoladas=doors.filter(([x,z])=>baseMain.has(`${x},${z}`)&&!bloq(x,z)&&!principal.has(`${x},${z}`)).length;
        const desconexas=portasIsoladas+isolados;
        const ocupadas=[...sala].filter(k=>{const [x,z]=k.split(",").map(Number);return bloq(x,z);}).length;
        const frac=ocupadas/sala.size;
        porTipo[tipo]??={n:0,bloq:0,fracMax:0,fracSoma:0}; const t=porTipo[tipo]; t.n++; t.fracSoma+=frac; t.fracMax=Math.max(t.fracMax,frac);
        if (desconexas>0){ falhas++; t.bloq++; }
        if (a===0 && sem===1 && amostras.length<4 && s.w>=15) amostras.push({tipo,s:{x:s.x,z:s.z,w:s.w,h:s.h,id:s.id}, cel:[...Array(s.h+2)].map((_,j)=>[...Array(s.w+2)].map((_,i)=>{const x=s.x-1+i,z=s.z-1+j; const T=m.c.cel(x,z); const b1=m.blocos.get(m.key(x,1,z)), b0=m.blocos.get(m.key(x,0,z)), f=m.blocos.get(m.key(x,-1,z)); return {t:T,b0:b0||"",b1:b1||"",f:f||""};}))});
      }
    }
  }
}
console.log("salas×desenhos testados:",total,"| portas desconectadas em",falhas); if (falhas>0 || total<500) { console.log("FALHA arenas fecham portas ou poucos casos"); process.exitCode=1; }
for (const [t,v] of Object.entries(porTipo)) console.log(t.padEnd(9),"n",v.n,"bloqueios",v.bloq,"ocupação média",(100*v.fracSoma/v.n).toFixed(1)+"%","máx",(100*v.fracMax).toFixed(0)+"%");

