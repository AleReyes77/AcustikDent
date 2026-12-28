import { $$ } from "../lib/env.ts";
import { estado } from "../lib/estado.ts";
import { gsap, porEscalones, ScrollTrigger } from "./scroll.ts";

/** Parte un texto en letras o palabras. El lector de pantalla sigue oyendo la frase entera. */
export function partir(elemento: HTMLElement, por: "letra" | "palabra" = "letra"): HTMLElement[] {
  const hechas = $$(".letra", elemento);
  if (hechas.length) return hechas;
  const piezas: HTMLElement[] = [];
  const entero = document.createElement("span");
  entero.className = "oculto";
  entero.textContent = elemento.textContent!.trim().replace(/\s+/g, " ");
  const renglones = $$(".linea", elemento);
  for (const renglon of renglones.length ? renglones : [elemento]) {
    const palabras = renglon.textContent!.trim().split(/\s+/);
    renglon.textContent = "";
    if (renglon !== elemento) renglon.ariaHidden = "true";
    const caja = renglon === elemento ? renglon.appendChild(Object.assign(document.createElement("span"), { ariaHidden: "true" })) : renglon;
    palabras.forEach((palabra, n) => {
      const bloque = document.createElement("span");
      bloque.className = "palabra";
      for (const texto of por === "letra" ? palabra : [palabra]) {
        const letra = document.createElement("span");
        letra.className = "letra";
        letra.textContent = texto;
        bloque.append(letra);
        piezas.push(letra);
      }
      caja.append(...(n ? [" ", bloque] : [bloque]));
    });
  }
  elemento.prepend(entero);
  return piezas;
}

/** Los títulos entran fuertes y se van callando hasta su peso final. */
export function callar(titulos: HTMLElement[]): void {
  for (const titulo of titulos) {
    const letras = partir(titulo);
    gsap.fromTo(letras, { fontWeight: 900, opacity: 0, yPercent: 34 }, {
      modifiers: porEscalones, fontWeight: 260, opacity: 1, yPercent: 0, ease: "power2.out", stagger: 0.035,
      scrollTrigger: { trigger: titulo, start: "top 96%", end: "top 38%", scrub: 0.6 },
    });
    if (titulo.closest(".acto__foro")) continue; // dentro de una escena fija la salida es suya
    gsap.fromTo(letras, { fontWeight: 260, opacity: 1 }, {
      modifiers: porEscalones, fontWeight: 1, opacity: 0, ease: "none", stagger: 0.02, immediateRender: false,
      scrollTrigger: { trigger: titulo, start: "bottom 26%", end: "bottom -4%", scrub: 0.4 },
    });
  }
}

/** En páginas interiores no hay recorrido: el título se calla solo al llegar. */
export function callarAlLlegar(titulo: HTMLElement): void {
  gsap.fromTo(partir(titulo), { fontWeight: 900, opacity: 0, yPercent: 30 }, { modifiers: porEscalones, fontWeight: 300, opacity: 1, yPercent: 0, duration: 1.3, ease: "expo.out", stagger: 0.03 });
}

/**
 * El título de la portada: una onda de peso recorre las letras sin parar.
 * Cerca del cursor suenan más fuerte y, al bajar, se callan.
 */
export function onda(titulo: HTMLElement): { callado: number; entrada: number } {
  const letras = partir(titulo);
  const mando = { callado: 0, entrada: 0 };
  const pesos = new Array<number>(letras.length).fill(0);
  let centros: [number, number][] = [];
  const medir = (): void => {
    centros = letras.map((letra) => {
      const caja = letra.getBoundingClientRect();
      return [caja.left + caja.width / 2, caja.top + caja.height / 2];
    });
  };
  document.fonts.ready.then(medir);
  ScrollTrigger.addEventListener("refresh", medir);
  gsap.ticker.add((tiempo) => {
    if (mando.callado >= 1) return;
    const px = (estado.x + 1) * 0.5 * innerWidth;
    const py = (estado.y + 1) * 0.5 * innerHeight;
    const radio = innerWidth * 0.13;
    letras.forEach((letra, n) => {
      const [x, y] = centros[n] ?? [0, 0];
      const cerca = Math.exp(-((x - px) ** 2 + (y - py) ** 2) / (radio * radio));
      const base = 430 + 330 * Math.sin(tiempo * 1.7 - n * 0.42) + 480 * cerca;
      const entra = Math.min(1, Math.max(0, mando.entrada * 2 - (n / letras.length)));
      const peso = Math.round(Math.min(900, Math.max(1, (900 + (base - 900) * entra) * (1 - mando.callado))) / 6) * 6 + 1;
      if (peso !== pesos[n]) {
        letra.style.fontWeight = String(Math.min(900, peso));
        pesos[n] = peso;
      }
      letra.style.opacity = String(entra * (1 - mando.callado ** 2));
    });
  });
  return mando;
}
