import { $, $$ } from "../lib/env.ts";
import { frenar } from "./scroll.ts";

/** La foto o el video en grande. */
export function visor(): void {
  const dialogo = $<HTMLDialogElement>("[data-visor]");
  const medio = $("[data-visor-medio]");
  const texto = $("[data-visor-texto]");
  const cuadros = $$<HTMLButtonElement>("[data-cuadro]");
  if (!dialogo || !medio || !texto || !cuadros.length) return;
  let actual = 0;
  const poner = (n: number): void => {
    actual = (n + cuadros.length) % cuadros.length;
    const cuadro = cuadros[actual]!;
    const titulo = $<HTMLImageElement>("img", cuadro)!.alt;
    if (cuadro.dataset.video) {
      const video = document.createElement("video");
      Object.assign(video, { src: cuadro.dataset.video, poster: cuadro.dataset.grande, controls: true, loop: true, muted: true, autoplay: true, playsInline: true, ariaLabel: titulo });
      medio.replaceChildren(video);
    } else medio.replaceChildren(Object.assign(new Image(), { src: cuadro.dataset.grande, alt: titulo }));
    texto.textContent = titulo;
  };
  cuadros.forEach((cuadro, n) => cuadro.addEventListener("click", () => {
    poner(n);
    dialogo.showModal();
    frenar(true);
  }));
  for (const boton of $$("[data-visor-paso]", dialogo)) boton.addEventListener("click", () => poner(actual + Number(boton.dataset.visorPaso)));
  dialogo.addEventListener("keydown", (evento) => {
    if (evento.key === "ArrowRight") poner(actual + 1);
    if (evento.key === "ArrowLeft") poner(actual - 1);
  });
  $("[data-visor-cerrar]", dialogo)!.addEventListener("click", () => dialogo.close());
  dialogo.addEventListener("close", () => {
    medio.replaceChildren();
    frenar(false);
  });
}
