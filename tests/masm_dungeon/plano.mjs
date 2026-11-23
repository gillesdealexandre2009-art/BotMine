import { melhorPlano, aplicarFormas } from "../../addon/vulpus_bp/scripts/sistemas/masm_plano.js";
const CFG=[{N:120,salas:9},{N:130,salas:11},{N:140,salas:13},{N:150,salas:15},{N:170,salas:17},{N:190,salas:19}];
for (let a=0;a<6;a++){
  let falhas=0, n=0, st={w:[],h:[],ent:[],boss:[],salas:[],larg:new Set(),laços:[]};
  for (let sem=1; sem<=60; sem++){
    try{
      const p=melhorPlano({N:CFG[a].N,salas:CFG[a].salas,semente:sem*104729+a});
      n++;
      st.salas.push(p.salas.length);
      for(const s of p.salas){ st.w.push(Math.min(s.w,s.h)); }
      const e=p.salas.find(s=>s.id===p.entradaId), b=p.salas.find(s=>s.id===p.bossId);
      st.ent.push(Math.min(e.w,e.h)); st.boss.push(Math.min(b.w,b.h));
      for(const c of p.corredores) st.larg.add(c.larg);
    }catch(e){ falhas++; }
  }
  const mm=(l)=>`${Math.min(...l)}..${Math.max(...l)} (média ${(l.reduce((x,y)=>x+y,0)/l.length).toFixed(1)})`;
  if (falhas>0 || n<60) { console.log('FALHA planta inválida em', a+1); process.exitCode=1; }
  if (Math.min(...st.w)<13) { console.log('FALHA sala menor que 13 no andar', a+1); process.exitCode=1; }
  if (Math.min(...st.ent)<23) { console.log('FALHA entrada menor que 23 no andar', a+1); process.exitCode=1; }
  if (Math.min(...st.boss)<21) { console.log('FALHA arena do boss menor que 21 no andar', a+1); process.exitCode=1; }
  console.log(`andar ${a+1} N=${CFG[a].N}: ok ${n}/60, falhas ${falhas} | salas ${mm(st.salas)} | menor lado ${mm(st.w)} | entrada ${mm(st.ent)} | boss ${mm(st.boss)} | larguras ${[...st.larg].sort()}`);
}

