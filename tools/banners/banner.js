// lê ?cfg=<json> e monta o banner: {titulo, sub, retrato, cena, icones:[{i,x,y,w,r}], longo, alto, html}
const cfg = JSON.parse(new URLSearchParams(location.search).get("cfg"));
document.getElementById("cena").style.backgroundImage = `url(/SiteMine/img/cenas/${cfg.cena}.webp)`;
document.getElementById("retrato").src = `/BotVulpus/tools/banners/retratos/${cfg.retrato}.webp`;
const raiz = document.getElementById("b");
raiz.classList.add(`lado-${cfg.lado || "esq"}`, `fundo-${cfg.fundo || "madeira"}`, `tipo-${cfg.tipo || "madeira"}`);
document.getElementById("quadro").style.setProperty("--rot", `${cfg.rot ?? -2}deg`);
const det = document.getElementById("detalhe");
if ((cfg.tipo || "madeira") === "madeira") det.src = `/BotVulpus/assets/painel/icones/${cfg.detalhe || "lampiao"}.png`;
else det.removeAttribute("src");
if (cfg.pos) document.getElementById("cena").style.backgroundPosition = cfg.pos;
if (cfg.alto) document.getElementById("b").classList.add("alto");
const t = document.getElementById("titulo");
t.innerHTML = cfg.titulo;
if (cfg.longo) t.classList.add("longo");
if (cfg.sub) document.getElementById("sub").textContent = cfg.sub;
else document.getElementById("sub").remove();
if (cfg.html) document.getElementById("texto").insertAdjacentHTML("beforeend", cfg.html);
for (const ic of cfg.icones || []) {
  const im = document.createElement("img");
  im.src = `/SiteMine/img/vulpus/${ic.i}.webp`;
  im.style.cssText = `left:${ic.x}px;top:${ic.y}px;width:${ic.w || 84}px;transform:rotate(${ic.r || 0}deg)`;
  document.getElementById("icones").appendChild(im);
}
