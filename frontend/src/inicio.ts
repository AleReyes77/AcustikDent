import { $, $$, calm } from "./lib/env.ts";
import * as actos from "./actos.ts";
import type { Mundo } from "./gl/mundo.ts";
import { fader } from "./ui/fader.ts";
import { callar } from "./ui/letras.ts";
import { mapa } from "./ui/mapa.ts";
import { gsap, ScrollTrigger } from "./ui/scroll.ts";
import { sonido } from "./ui/sonido.ts";
import { visor } from "./ui/visor.ts";

const raiz = document.documentElement;

/** Cuenta de 100 a 0 mientras carga la escena; no hace esperar más de lo que tarda. */
function abertura(): (lista: () => void) => void {
  const caja = $(".abertura");
  const numero = $("[data-abertura]");
  if (!raiz.classList.contains("abriendo") || !caja || !numero) return (lista) => lista();
  const cuenta = { v: 100 };
  const pintar = (): void => {
    numero.textContent = String(Math.round(cuenta.v));
    numero.style.fontWeight = String(Math.round(1 + cuenta.v * 8.99));
  };
  const baja = gsap.to(cuenta, { v: 24, duration: 1.5, ease: "power2.out", onUpdate: pintar });
  return (lista) => {
    baja.kill();
    gsap.timeline({ onComplete: () => raiz.classList.remove("abriendo") })
      .to(cuenta, { v: 0, duration: 0.55, ease: "power2.in", onUpdate: pintar })
      .to(numero, { opacity: 0, duration: 0.25 }, ">")
      .fromTo(caja, { clipPath: "polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)" }, { keyframes: { clipPath: ["polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)", "polygon(0% 0%, 100% 34%, 100% 66%, 0% 100%)", "polygon(0% 50%, 100% 50%, 100% 50%, 0% 50%)"] }, duration: 1, ease: "expo.inOut" }, "<")
      .call(lista, [], "<0.35");
  };
}

/** Los videos sueltos solo se cargan y corren cuando están a la vista. */
function videosPerezosos(): void {
  const vigia = new IntersectionObserver((entradas) => {
    for (const { target, isIntersecting } of entradas) {
      const video = target as HTMLVideoElement;
      if (!isIntersecting) {
        video.pause();
        continue;
      }
      video.src ||= video.dataset.videoPerezoso!;
      void video.play().catch(() => undefined);
    }
  }, { rootMargin: "20%" });
  for (const video of $$("[data-video-perezoso]")) vigia.observe(video);
}

export async function inicio(): Promise<void> {
  visor();
  const cajaMapa = $("[data-mapa]");
  const verMapa = (): void => {
    if (cajaMapa) void mapa(cajaMapa).catch(() => undefined);
  };
  if (calm) return verMapa(); // quieto y legible: sin escenas fijas, sin 3D
  const abrir = abertura();
  const tocar = sonido();
  videosPerezosos();

  let mundo: Mundo | null = null;
  const lienzo = $<HTMLCanvasElement>("[data-lienzo]");
  const escena = lienzo
    ? import("./gl/mundo.ts").then(({ crearMundo }) => crearMundo(lienzo)).catch(() => null)
    : Promise.resolve(null);
  // En una conexión lenta se abre igual, con las fotos normales, y la escena entra cuando llega.
  mundo = await Promise.race([escena, new Promise<null>((lista) => setTimeout(lista, 4500, null))]);
  await document.fonts.ready;

  const preparar = (con: Mundo): void => {
    raiz.classList.add("gl");
    con.alTocar(tocar);
    con.medir();
    ScrollTrigger.addEventListener("refresh", con.medir);
  };
  if (mundo) preparar(mundo);
  else void escena.then((tarde) => {
    if (tarde) preparar((mundo = tarde));
  });

  const llega = actos.portada();
  actos.visita();
  actos.tratamientos(() => mundo);
  actos.experiencias();
  actos.laboratorio();
  actos.especialistas();
  actos.galeria(() => mundo);
  actos.reservas();
  actos.opiniones();
  actos.pie();
  callar($$("[data-callar]"));
  fader();
  verMapa();
  ScrollTrigger.refresh();
  if (location.hash.length > 1) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  abrir(llega);
}
