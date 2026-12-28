import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";
import { calm, fine } from "../lib/env.ts";

gsap.registerPlugin(ScrollTrigger);
gsap.config({ nullTargetWarn: false }); // no todas las páginas tienen todas las piezas
// La barra de direcciones del teléfono cambia el alto al bajar: recalcular ahí daría saltos.
ScrollTrigger.config({ ignoreMobileResize: true });

/** Lenis solo con ratón: en pantallas táctiles el desplazamiento del sistema ya es mejor. */
export const lenis = calm || !fine ? null : new Lenis({ lerp: 0.095, wheelMultiplier: 0.9 });

if (lenis) {
  lenis.on("scroll", ScrollTrigger.update);
  gsap.ticker.add((tiempo) => lenis.raf(tiempo * 1000));
}
gsap.ticker.lagSmoothing(0);

export function irA(destino: HTMLElement | number, duracion = 2): void {
  const y = typeof destino === "number" ? destino : destino.getBoundingClientRect().top + scrollY;
  // Un viaje de veinte pantallas cansa: a partir de cierta distancia, se salta.
  const lejos = Math.abs(y - scrollY) > innerHeight * 9;
  if (lenis) lenis.scrollTo(y, { duration: lejos ? 2.6 : duracion, easing: (t) => (t < 0.5 ? 8 * t ** 4 : 1 - (-2 * t + 2) ** 4 / 2), force: true });
  else scrollTo({ top: y, behavior: calm || lejos ? "auto" : "smooth" });
}

/**
 * El grosor de las letras avanza de 30 en 30. A la vista es continuo, pero el navegador reutiliza cada
 * versión de la fuente en lugar de fabricar una nueva por letra y por cuadro.
 */
export const porEscalones = {
  fontWeight: (peso: string | number): number => Math.min(900, Math.max(1, Math.round(Number.parseFloat(String(peso)) / 30) * 30)),
};

export const frenar = (quieto: boolean): void => {
  if (quieto) lenis?.stop();
  else lenis?.start();
};

export { gsap, ScrollTrigger };
