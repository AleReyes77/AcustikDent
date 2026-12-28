import { $, $$, clamp } from "../lib/env.ts";
import { estado } from "../lib/estado.ts";
import { irA, lenis, ScrollTrigger } from "./scroll.ts";

/** El fader de la derecha: marca por dónde vas y, si lo arrastras, te lleva. */
export function fader(): void {
  const caja = $("[data-fader]");
  const mando = $("[data-fader-mando]");
  const texto = $("[data-fader-texto]");
  if (!caja || !mando || !texto) return;
  const secciones = $$(".acto[data-nombre], #pie");
  let alto = 0;
  let lugares: number[] = [];
  let dicho = "";
  let agarrado = false;
  const medir = (): void => {
    alto = caja.clientHeight;
    lugares = secciones.map((seccion) => seccion.offsetTop);
  };
  const pintar = (avance: number): void => {
    estado.volumen = 1 - avance;
    mando.style.transform = texto.style.transform = `translateY(${avance * alto}px)`;
    const y = avance * ScrollTrigger.maxScroll(window) + innerHeight * 0.5;
    const aqui = secciones[lugares.findLastIndex((lugar) => lugar <= y)];
    const decir = `${Math.round((1 - avance) * 100)}, ${aqui?.dataset.nombre ?? "Contacto"}`;
    if (decir !== dicho) texto.textContent = dicho = decir;
  };
  ScrollTrigger.create({ start: 0, end: "max", onUpdate: ({ progress }) => pintar(progress), onRefresh: ({ progress }) => (medir(), pintar(progress)) });
  medir();
  pintar(0);

  const llevar = (evento: PointerEvent, inmediato: boolean): void => {
    const marco = caja.getBoundingClientRect();
    const y = clamp((evento.clientY - marco.top) / marco.height) * ScrollTrigger.maxScroll(window);
    if (!inmediato) irA(y);
    else if (lenis) lenis.scrollTo(y, { lerp: 0.16 });
    else scrollTo(0, y);
  };
  caja.addEventListener("pointerdown", (evento) => {
    agarrado = evento.target === mando;
    caja.setPointerCapture(evento.pointerId);
    caja.classList.add("moviendo");
    if (!agarrado) llevar(evento, false);
  });
  caja.addEventListener("pointermove", (evento) => {
    if (caja.hasPointerCapture(evento.pointerId) && (agarrado || Math.abs(evento.movementY) > 1)) {
      agarrado = true;
      llevar(evento, true);
    }
  });
  for (const fin of ["pointerup", "pointercancel"] as const) caja.addEventListener(fin, () => {
    agarrado = false;
    caja.classList.remove("moviendo");
  });
}
