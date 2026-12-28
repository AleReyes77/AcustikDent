import { $, $$, calm, fine } from "../lib/env.ts";
import { frenar, gsap, porEscalones } from "./scroll.ts";

/** Menú a pantalla completa. Es un <dialog>: el foco y la tecla Escape ya vienen resueltos. */
export function menu(): void {
  const dialogo = $<HTMLDialogElement>("#menu");
  const boton = $("[data-abre-menu]");
  const marco = $("[data-menu-foto]");
  if (!dialogo || !boton || !marco) return;
  const enlaces = $$<HTMLAnchorElement>("[data-foto]", dialogo);
  let vista = "";
  const mostrar = (enlace: HTMLAnchorElement): void => {
    if (!fine || vista === enlace.dataset.foto) return;
    vista = enlace.dataset.foto!;
    const foto = Object.assign(new Image(), { alt: "", src: vista });
    foto.decode().then(() => {
      if (foto.src.endsWith(vista) === false) return;
      marco.append(foto);
      if (!calm) {
        gsap.fromTo(foto, { clipPath: "polygon(0 50%, 100% 50%, 100% 50%, 0 50%)" }, { clipPath: "polygon(0 0%, 100% 0%, 100% 100%, 0 100%)", duration: 0.9, ease: "expo.out" });
        gsap.fromTo(foto, { scale: 1.3 }, { scale: 1.06, duration: 7, ease: "power2.out" });
      }
      while (marco.childElementCount > 2) marco.firstElementChild!.remove();
    }).catch(() => undefined);
  };
  boton.addEventListener("click", () => {
    dialogo.showModal();
    frenar(true);
    mostrar(enlaces[0]!);
    if (!calm) gsap.fromTo(enlaces, { fontWeight: 900, opacity: 0, x: -40 }, { modifiers: porEscalones, fontWeight: 300, opacity: 1, x: 0, duration: 0.9, ease: "expo.out", stagger: 0.05, delay: 0.12, clearProps: "all" });
  });
  dialogo.addEventListener("close", () => frenar(false));
  dialogo.addEventListener("click", (evento) => {
    if ((evento.target as Element).closest("[data-cierra-menu], a[href]")) dialogo.close();
  });
  for (const enlace of enlaces) for (const tipo of ["pointerenter", "focus"]) enlace.addEventListener(tipo, () => mostrar(enlace));
}

/** Un aro que crece sobre lo que se puede tocar y, donde hace falta, dice qué hacer. */
export function cursor(): void {
  const cursor = $(".cursor");
  const texto = $(".cursor span");
  if (!cursor || !texto || !fine || calm) return;
  document.documentElement.classList.add("con-cursor");
  const x = gsap.quickTo(cursor, "x", { duration: 0.24, ease: "power3" });
  const y = gsap.quickTo(cursor, "y", { duration: 0.24, ease: "power3" });
  addEventListener("pointermove", (evento) => {
    x(evento.clientX);
    y(evento.clientY);
    const sobre = evento.target instanceof Element ? evento.target : null;
    const accion = sobre?.closest("a, button, label, summary, .fader__mando");
    const habla = accion ? null : sobre?.closest<HTMLElement>("[data-cursor]");
    if (habla) texto.textContent = habla.dataset.cursor!;
    cursor.classList.add("visible");
    cursor.classList.toggle("encima", Boolean(accion));
    cursor.classList.toggle("habla", Boolean(habla));
    cursor.classList.toggle("escribe", Boolean(sobre?.closest("input, select, textarea")));
  }, { passive: true });
  document.documentElement.addEventListener("pointerleave", () => cursor.classList.remove("visible"));
}

/** Botones que se acercan un poco al cursor. */
export function imanes(): void {
  if (!fine || calm) return;
  for (const elemento of $$("[data-iman]")) {
    const x = gsap.quickTo(elemento, "x", { duration: 0.7, ease: "elastic.out(1, 0.45)" });
    const y = gsap.quickTo(elemento, "y", { duration: 0.7, ease: "elastic.out(1, 0.45)" });
    elemento.addEventListener("pointermove", (evento) => {
      const caja = elemento.getBoundingClientRect();
      x((evento.clientX - caja.left - caja.width / 2) * 0.26);
      y((evento.clientY - caja.top - caja.height / 2) * 0.4);
    });
    elemento.addEventListener("pointerleave", () => {
      x(0);
      y(0);
    });
  }
}

/** Formularios que preguntan antes de algo que no se deshace, y los que se envían solos. */
export function formularios(): void {
  for (const form of $$<HTMLFormElement>("form[data-confirma]")) {
    form.addEventListener("submit", (evento) => {
      if (!confirm(form.dataset.confirma)) evento.preventDefault();
    });
  }
  for (const form of $$<HTMLFormElement>("form[data-envia-solo]")) form.addEventListener("change", () => form.requestSubmit());
}

const cuando = new Intl.DateTimeFormat("es-NI", { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "America/Managua" });
export const decirHora = (iso: string): string => cuando.format(new Date(iso)).replace(/,? (?:a las )?(\d\d:\d\d)$/, " a las $1").replace(/^(\p{L}+),/u, "$1");

/** Escribe en la página la próxima hora libre de cada tratamiento, tal como está la agenda. */
export async function proximas(): Promise<void> {
  const huecos = $$("[data-libre]");
  const portada = $("[data-proxima]");
  if (!huecos.length && !portada) return;
  const respuesta = await fetch("/api/proximas/", { headers: { Accept: "application/json" } });
  if (!respuesta.ok) return;
  const { proximas: horas } = (await respuesta.json()) as { proximas: Record<string, string | null> };
  for (const hueco of huecos) {
    const slug = hueco.dataset.slug ?? hueco.closest<HTMLElement>("[data-slug]")?.dataset.slug ?? "";
    if (slug in horas) hueco.textContent = horas[slug] ? decirHora(horas[slug]) : "Sin horas en los próximos tres meses";
  }
  const primera = Object.values(horas).filter((h) => h !== null).sort()[0];
  if (portada && primera) {
    portada.textContent = `La próxima hora libre es el ${decirHora(primera)}.`;
    portada.hidden = false;
  }
}
