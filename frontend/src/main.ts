import "@fontsource-variable/hepta-slab/wght.css";
import "@fontsource-variable/instrument-sans/standard.css";
import "./estilos/base.css";
import "./estilos/marco.css";
import "./estilos/inicio.css";
import "./estilos/cita.css";
import "./estilos/hojas.css";

import { $, $$, calm } from "./lib/env.ts";
import { cita } from "./ui/cita.ts";
import { callarAlLlegar } from "./ui/letras.ts";
import { cursor, formularios, imanes, menu, proximas } from "./ui/marco.ts";
import { gsap, irA, ScrollTrigger } from "./ui/scroll.ts";

const raiz = document.documentElement;
menu();
cursor();
imanes();
formularios();
for (const form of $$<HTMLFormElement>("[data-cita]")) cita(form);
void proximas().catch(() => undefined);

/* Tinta clara u oscura en la barra, según la escena que hay detrás. */
const vigia = new IntersectionObserver((entradas) => {
  for (const { isIntersecting, target } of entradas) {
    if (!isIntersecting) continue;
    raiz.dataset.tinta = (target as HTMLElement).dataset.tinta;
    raiz.classList.toggle("fluye", !$(".acto__foro", target));
  }
}, { rootMargin: "-12% 0px -86% 0px" });
for (const seccion of $$("body [data-tinta]")) vigia.observe(seccion);

let alturaAntes = scrollY;
raiz.classList.toggle("arriba", scrollY < 60);
addEventListener("scroll", () => {
  raiz.classList.toggle("arriba", scrollY < 60);
  if (Math.abs(scrollY - alturaAntes) < 6) return;
  raiz.classList.toggle("baja", scrollY > alturaAntes && scrollY > 120);
  alturaAntes = scrollY;
}, { passive: true });

/* Con la agenda en pantalla, el botón de reservar de la barra se retira. */
const agenda = new IntersectionObserver((entradas) => {
  raiz.classList.toggle("reservando", entradas.some((entrada) => entrada.isIntersecting));
}, { rootMargin: "-10% 0px -40% 0px" });
for (const form of $$("[data-cita]")) agenda.observe(form);

/* Enlaces dentro de la misma página. */
document.addEventListener("click", (evento) => {
  if (evento.defaultPrevented || evento.metaKey || evento.ctrlKey || evento.shiftKey || !(evento.target instanceof Element)) return;
  const enlace = evento.target.closest<HTMLAnchorElement>("a[href]");
  if (!enlace) return;
  const reservas = document.getElementById("reservas");
  const pide = enlace.matches("[data-a-reservas], [data-reserva], [data-reserva-con]");
  let destino: HTMLElement | null = null;
  if (pide && reservas) {
    destino = reservas;
    const { reserva: tratamiento, reservaCon: especialista } = enlace.dataset;
    if (tratamiento || especialista) $("[data-cita]")!.dispatchEvent(new CustomEvent("elegir", { detail: { tratamiento, especialista } }));
  } else if (enlace.hash.length > 1 && enlace.pathname === location.pathname) destino = document.getElementById(enlace.hash.slice(1));
  if (!destino) return;
  evento.preventDefault();
  history.pushState(null, "", `#${destino.id}`);
  irA(destino);
  destino.tabIndex = -1;
  destino.focus({ preventScroll: true });
});

if (raiz.dataset.pagina === "inicio") {
  const { inicio } = await import("./inicio.ts");
  await inicio();
} else if (!calm) {
  for (const titulo of $$("[data-callar]")) {
    if (titulo.closest(".pasos")) ScrollTrigger.create({ trigger: titulo, start: "top 85%", once: true, onEnter: () => callarAlLlegar(titulo) });
    else callarAlLlegar(titulo);
  }
  for (const paso of $$(".paso")) gsap.from(paso, { x: -80, opacity: 0, ease: "none", scrollTrigger: { trigger: paso, start: "top 96%", end: "top 66%", scrub: 0.5 } });
  const atencion = $("[data-atencion]");
  if (atencion) {
    const abre = { trigger: ".pasos", start: "top 70%", end: "top 5%", scrub: 0.5 };
    gsap.fromTo(atencion, { clipPath: "polygon(100% 0%, 100% 0%, 100% 100%, 100% 88%)" }, { clipPath: "polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)", ease: "none", scrollTrigger: abre });
    gsap.fromTo($("img", atencion)!, { scale: 1.3, xPercent: 9 }, { scale: 1.06, xPercent: -2, ease: "none", scrollTrigger: { trigger: ".pasos", start: "top bottom", end: "bottom top", scrub: true } });
  }
  gsap.from(".ficha > *, .boleto__acciones > *, .datos > *", { opacity: 0, y: 24, duration: 0.9, ease: "expo.out", stagger: 0.05, delay: 0.25, clearProps: "all" });
}
