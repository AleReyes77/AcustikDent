import { $, $$, calm, clamp, fine } from "../lib/env.ts";
import { distancia } from "../lib/agenda.ts";
import { gsap, ScrollTrigger } from "./scroll.ts";

interface Datos {
  calles: number[][];
  parques: number[][];
  rotulos: [string, number, number][];
}

const ANCHOS = [0.7, 1.3, 2.4, 3.6];

/**
 * El barrio en un lienzo: calles reales que se encienden con ondas que salen de la clínica.
 * Se arrastra, se acerca y, al tocar un punto, dice a cuánto queda.
 */
export async function mapa(caja: HTMLElement): Promise<void> {
  const lienzo = $<HTMLCanvasElement>("canvas", caja)!;
  const lapiz = lienzo.getContext("2d")!;
  const decir = $("[data-distancia]");
  const respuesta = await fetch(caja.dataset.mapa!);
  if (!respuesta.ok) return;
  const { calles, parques, rotulos } = (await respuesta.json()) as Datos;

  const trazar = (puntos: number[], desde: number, camino: Path2D): void => {
    camino.moveTo(puntos[desde]!, puntos[desde + 1]!);
    for (let n = desde + 2; n < puntos.length; n += 2) camino.lineTo(puntos[n]!, puntos[n + 1]!);
  };
  const clases = ANCHOS.map(() => new Path2D());
  for (const calle of calles) trazar(calle, 1, clases[calle[0]!]!);
  const verde = new Path2D();
  for (const parque of parques) trazar(parque, 0, verde);

  const nitidez = Math.min(devicePixelRatio, 1.5);
  const capas = [document.createElement("canvas"), document.createElement("canvas"), document.createElement("canvas")] as const;
  const [quieta, viva, mezcla] = capas;
  let ancho = 0;
  let alto = 0;
  let centro = { x: 0, y: 0 };
  const vista = { x: 0, y: 0, zoom: 1, alcance: calm ? 1 : 0 };
  let marca: { x: number; y: number } | null = null;
  let sucia = true;

  const escala = (): number => (Math.max(ancho, alto) / 2300) * vista.zoom;
  const ubicar = (g: CanvasRenderingContext2D): void => g.setTransform(escala(), 0, 0, escala(), centro.x + vista.x * escala(), centro.y + vista.y * escala());

  function medir(): void {
    ancho = Math.round(lienzo.clientWidth * nitidez);
    alto = Math.round(lienzo.clientHeight * nitidez);
    for (const capa of [lienzo, ...capas]) [capa.width, capa.height] = [ancho, alto];
    // La clínica queda a la derecha del texto; en teléfono, debajo.
    centro = innerWidth > 800 ? { x: ancho * 0.64, y: alto * 0.5 } : { x: ancho * 0.5, y: alto * 0.66 };
    sucia = true;
  }

  const tintas = [[quieta, "rgb(228 226 217 / 0.34)", "rgb(42 48 38 / 0.85)"], [viva, "#e8ce93", "rgb(140 106 72 / 0.8)"]] as const;
  function pintarCapas(cuales: readonly (typeof tintas)[number][] = tintas): void {
    sucia = false;
    for (const [capa, color, parque] of cuales) {
      const g = capa.getContext("2d")!;
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, ancho, alto);
      ubicar(g);
      g.fillStyle = parque;
      g.fill(verde);
      g.strokeStyle = color;
      g.lineCap = g.lineJoin = "round";
      clases.forEach((camino, clase) => {
        g.lineWidth = (ANCHOS[clase]! * nitidez * (0.75 + vista.zoom * 0.25)) / escala();
        g.stroke(camino);
      });
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.font = `560 ${13.5 * nitidez}px "Instrument Sans Variable", sans-serif`;
      g.textAlign = "center";
      g.fillStyle = "#f1ede2";
      g.strokeStyle = "rgb(20 18 14 / 0.9)";
      g.lineWidth = 4 * nitidez;
      const ocupado: number[][] = [];
      for (const [nombre, rx, ry] of rotulos) {
        const [x, y] = [centro.x + (rx + vista.x) * escala(), centro.y + (ry + vista.y) * escala()];
        const mitad = g.measureText(nombre).width / 2 + 8 * nitidez;
        if (x - mitad < 0 || x + mitad > ancho || y < 0 || y > alto || (innerWidth > 800 && x - mitad < ancho * 0.44)) continue;
        if (ocupado.some(([ox, oy, om]) => Math.abs(x - ox!) < mitad + om! && Math.abs(y - oy!) < 22 * nitidez)) continue;
        ocupado.push([x, y, mitad]);
        g.strokeText(nombre, x, y);
        g.fillText(nombre, x, y);
      }
    }
  }

  function cuadro(tiempo: number): void {
    if (sucia) pintarCapas();
    const [x, y] = [centro.x + vista.x * escala(), centro.y + vista.y * escala()];
    const lejos = Math.hypot(ancho, alto);
    lapiz.clearRect(0, 0, ancho, alto);
    lapiz.globalAlpha = clamp(vista.alcance * 1.6);
    lapiz.drawImage(quieta, 0, 0);
    lapiz.globalAlpha = 1;

    /* Las ondas: se pinta un anillo de luz y dentro solo quedan las calles encendidas. */
    const g = mezcla.getContext("2d")!;
    g.globalCompositeOperation = "source-over";
    g.clearRect(0, 0, ancho, alto);
    for (let n = 0; n < 3; n++) {
      const t = calm ? 0.12 : (tiempo * 0.085 + n / 3) % 1;
      const radio = Math.max(2, t * lejos * 0.75 * vista.alcance);
      const grueso = lejos * 0.085;
      const luz = g.createRadialGradient(x, y, Math.max(0, radio - grueso), x, y, radio + grueso * 0.35);
      const fuerza = (1 - t) ** 1.3 * vista.alcance;
      luz.addColorStop(0, "rgb(0 0 0 / 0)");
      luz.addColorStop(0.75, `rgb(0 0 0 / ${fuerza})`);
      luz.addColorStop(1, "rgb(0 0 0 / 0)");
      g.fillStyle = luz;
      g.fillRect(0, 0, ancho, alto);
    }
    g.globalCompositeOperation = "source-in";
    g.drawImage(viva, 0, 0);
    lapiz.drawImage(mezcla, 0, 0);

    if (marca) {
      const [mx, my] = [centro.x + (marca.x + vista.x) * escala(), centro.y + (marca.y + vista.y) * escala()];
      lapiz.strokeStyle = "#e8ce93";
      lapiz.lineWidth = 2.5 * nitidez;
      lapiz.setLineDash([9 * nitidez, 7 * nitidez]);
      lapiz.lineDashOffset = tiempo * 26 * nitidez;
      lapiz.beginPath();
      lapiz.moveTo(mx, my);
      lapiz.quadraticCurveTo((mx + x) / 2, Math.min(my, y) - Math.abs(mx - x) * 0.18, x, y);
      lapiz.stroke();
      lapiz.setLineDash([]);
      lapiz.fillStyle = "#f1ede2";
      lapiz.beginPath();
      lapiz.arc(mx, my, 6 * nitidez, 0, 7);
      lapiz.fill();
    }

    /* La clínica: la cuña del logotipo, latiendo. */
    const l = (34 + 4 * Math.sin(tiempo * 2.4)) * nitidez;
    lapiz.fillStyle = "#c39a4e";
    lapiz.beginPath();
    lapiz.moveTo(x - l * 0.5, y - l * 0.52);
    lapiz.lineTo(x + l * 0.75, y - l * 0.13);
    lapiz.lineTo(x + l * 0.75, y + l * 0.13);
    lapiz.lineTo(x - l * 0.5, y + l * 0.52);
    lapiz.fill();
    lapiz.fillStyle = "#14120e";
    lapiz.font = `900 ${l * 0.62}px "Hepta Slab Variable", serif`;
    lapiz.textAlign = "center";
    lapiz.textBaseline = "middle";
    lapiz.fillText("S", x - l * 0.16, y + l * 0.03);
    lapiz.textBaseline = "alphabetic";
  }

  const limitar = (): void => {
    vista.x = clamp(vista.x, -1300, 1300);
    vista.y = clamp(vista.y, -1300, 1300);
    sucia = true;
    if (calm) cuadro(0);
  };
  const acercar = (factor: number): void => {
    const zoom = clamp(vista.zoom * factor, 0.8, 5);
    if (calm) {
      vista.zoom = zoom;
      limitar();
    } else gsap.to(vista, { zoom, duration: 0.7, ease: "expo.out", onUpdate: limitar });
  };
  const marcar = (px: number, py: number): void => {
    marca = { x: (px - centro.x) / escala() - vista.x, y: (py - centro.y) / escala() - vista.y };
    if (decir) decir.textContent = distancia(Math.hypot(marca.x, marca.y));
    if (calm) cuadro(0);
  };

  let agarre: { x: number; y: number; id: number } | null = null;
  let movido = 0;
  lienzo.addEventListener("pointerdown", (evento) => {
    agarre = { x: evento.clientX, y: evento.clientY, id: evento.pointerId };
    movido = 0;
    if (fine) lienzo.setPointerCapture(evento.pointerId);
  });
  lienzo.addEventListener("pointermove", (evento) => {
    if (agarre?.id !== evento.pointerId) return;
    const [dx, dy] = [evento.clientX - agarre.x, evento.clientY - agarre.y];
    movido += Math.abs(dx) + Math.abs(dy);
    vista.x += (dx * nitidez) / escala();
    vista.y += (dy * nitidez) / escala();
    agarre = { x: evento.clientX, y: evento.clientY, id: evento.pointerId };
    limitar();
  });
  lienzo.addEventListener("pointerup", (evento) => {
    const caja = lienzo.getBoundingClientRect();
    if (agarre && movido < 8) marcar((evento.clientX - caja.left) * nitidez, (evento.clientY - caja.top) * nitidez);
    agarre = null;
  });
  lienzo.addEventListener("pointercancel", () => (agarre = null));
  lienzo.addEventListener("wheel", (evento) => {
    if (!evento.ctrlKey) return; // la rueda sola sigue bajando la página
    evento.preventDefault();
    acercar(evento.deltaY < 0 ? 1.25 : 0.8);
  }, { passive: false });
  lienzo.addEventListener("keydown", (evento) => {
    const pasos: Record<string, () => void> = {
      ArrowLeft: () => (vista.x += 90 / vista.zoom), ArrowRight: () => (vista.x -= 90 / vista.zoom),
      ArrowUp: () => (vista.y += 90 / vista.zoom), ArrowDown: () => (vista.y -= 90 / vista.zoom),
      "+": () => acercar(1.4), "-": () => acercar(0.71), Enter: () => marcar(ancho / 2, alto / 2),
    };
    const paso = pasos[evento.key];
    if (!paso) return;
    evento.preventDefault();
    paso();
    limitar();
  });
  for (const boton of $$("[data-zoom]", caja)) boton.addEventListener("click", () => acercar(Number(boton.dataset.zoom)));

  await document.fonts.ready;
  medir();
  addEventListener("resize", () => {
    medir();
    if (calm) cuadro(0);
  });
  if (calm) return cuadro(0);
  // El barrio entero tarda en dibujarse: se hace por partes y en ratos libres, antes de que se vea.
  for (const tinta of tintas) {
    await new Promise((sigue) => ("requestIdleCallback" in window ? requestIdleCallback(sigue, { timeout: 1500 }) : setTimeout(sigue, 200)));
    pintarCapas([tinta]);
    lapiz.drawImage(tinta[0], 0, 0);
  }
  let activa = false;
  ScrollTrigger.create({ trigger: caja, start: "top bottom", end: "bottom top", onToggle: ({ isActive }) => (activa = isActive) });
  gsap.fromTo(vista, { alcance: 0 }, { alcance: 1, ease: "none", scrollTrigger: { trigger: caja, start: "top 85%", end: "top 5%", scrub: 0.6 } });
  gsap.ticker.add((tiempo) => {
    if (activa) cuadro(tiempo);
  });
}
