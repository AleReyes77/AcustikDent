import { $, $$, clamp, fine, lerp, wide } from "./lib/env.ts";
import type { Mundo } from "./gl/mundo.ts";
import { onda, partir } from "./ui/letras.ts";
import { gsap, irA, porEscalones, ScrollTrigger } from "./ui/scroll.ts";

/* Las tres posturas de una cuña: cerrada en una línea, a medio abrir y abierta del todo. */
const LINEA = "polygon(0% 50%, 100% 50%, 100% 50%, 0% 50%)";
const CUNA = "polygon(0% 0%, 100% 34%, 100% 66%, 0% 100%)";
const LLENO = "polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)";
const FINAL = "polygon(0% 34%, 100% 0%, 100% 100%, 0% 66%)";

type Recorrido = (id: string, antes?: number) => { linea: gsap.core.Timeline; largo: number; acto: HTMLElement } | null;

/** Una línea de tiempo atada al recorrido de una sección fija, medida en alturas de pantalla. */
const recorrido: Recorrido = (id, antes = 0) => {
  const acto = document.getElementById(id);
  if (!acto) return null;
  const largo = acto.offsetHeight / innerHeight - 1 + antes;
  const linea = gsap.timeline({
    defaults: { ease: "none" },
    scrollTrigger: { trigger: acto, start: `top ${antes * 100}%`, end: "bottom bottom", scrub: 0.35 },
  });
  linea.set({}, {}, largo); // fija la duración aunque lo último termine antes
  return { linea, largo, acto };
};

export function portada(): () => void {
  const r = recorrido("portada");
  const titulo = $("[data-onda]");
  if (!r || !titulo) return () => undefined;
  const mando = onda(titulo);
  const [arriba, abajo] = $$(".linea", titulo);
  const pie = $(".portada__pie")!;
  r.linea
    .to(mando, { callado: 1, duration: 0.85 }, 0.08)
    .to(arriba!, { xPercent: -14, duration: 0.95 }, 0)
    .to(abajo!, { xPercent: 12, duration: 0.95 }, 0)
    .to(pie, { clipPath: "polygon(0% 48%, 100% 50%, 100% 50%, 0% 52%)", autoAlpha: 0, duration: 0.45 }, 0.12);
  return () => {
    gsap.to(mando, { entrada: 1, duration: 2.2, ease: "power3.out" });
    gsap.from(pie.children, { yPercent: 60, opacity: 0, duration: 1.4, ease: "expo.out", stagger: 0.12, delay: 0.5 });
  };
}

export function visita(): void {
  const r = recorrido("visita", 0.7);
  if (!r) return;
  const momentos = $$(".momento", r.acto);
  const numero = $("[data-decibeles] b")!;
  const caja = $("[data-decibeles]")!;
  const paso = (r.largo - 0.7) / momentos.length;
  const medida = { db: 88 };
  const decir = (): void => {
    numero.textContent = String(Math.round(medida.db));
    numero.style.fontWeight = String(Math.round(clamp((medida.db - 22) / 44, 0.02, 1) * 29.3 + 0.3) * 30);
  };
  r.linea.fromTo(caja, { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0.3);
  momentos.forEach((momento, n) => {
    const letras = partir($(".momento__titulo", momento)!);
    const texto = $(".momento__texto", momento)!;
    const entra = n === 0 ? 0.2 : 0.7 + n * paso - 0.06;
    const sale = 0.7 + (n + 1) * paso - 0.24;
    const lado = n % 2 ? 1 : -1;
    r.linea
      .set(momento, { visibility: "visible" }, entra)
      .fromTo(letras, { fontWeight: 900, opacity: 0, x: (k: number) => lado * (18 + (k % 5) * 14), yPercent: 20 }, { modifiers: porEscalones, fontWeight: 330, opacity: 1, x: 0, yPercent: 0, duration: 0.3, stagger: { amount: 0.16 }, ease: "power2.out" }, entra)
      .fromTo(texto, { clipPath: "polygon(0% 0%, 0% 34%, 0% 66%, 0% 100%)" }, { clipPath: "polygon(0% 0%, 104% 0%, 104% 100%, 0% 100%)", duration: 0.32, ease: "power1.inOut" }, entra + 0.14)
      .to(medida, { db: Number(momento.dataset.db), duration: 0.42, onUpdate: decir, ease: "power1.inOut" }, entra);
    if (n === momentos.length - 1) return;
    r.linea
      .to(letras, { modifiers: porEscalones, fontWeight: 1, opacity: 0, x: -lado * 40, duration: 0.18, stagger: { amount: 0.06, from: "end" } }, sale)
      .to(texto, { clipPath: "polygon(104% 0%, 104% 34%, 104% 66%, 104% 100%)", duration: 0.2 }, sale)
      .set(momento, { visibility: "hidden" }, sale + 0.25);
  });
}

export function tratamientos(escena: () => Mundo | null): void {
  const acto = document.getElementById("tratamientos");
  const lista = $("[data-piezas]");
  if (!acto || !lista) return;
  const piezas = $$(".pieza", lista);
  const nombres = piezas.map((pieza) => $<HTMLButtonElement>(".pieza__nombre", pieza)!);
  const fichas = piezas.map((pieza) => $(".pieza__ficha", pieza)!);
  let actual = -1;

  const activar = (n: number): void => {
    if (n === actual) return;
    const antes = fichas[actual];
    actual = n;
    nombres.forEach((nombre, k) => {
      const lejos = Math.abs(k - n);
      nombre.ariaExpanded = String(k === n);
      gsap.to(nombre, { modifiers: porEscalones, fontWeight: 830 / (1 + lejos * 1.7) + 20, opacity: wide.matches ? 1 - Math.min(0.42, lejos * 0.09) : Number(k === n), x: k === n && wide.matches ? 18 : 0, duration: 0.7, ease: "expo.out", overwrite: true });
    });
    if (antes) gsap.to(antes, { autoAlpha: 0, clipPath: FINAL, duration: 0.3, ease: "power2.in", overwrite: true });
    const ficha = fichas[n]!;
    gsap.fromTo(ficha, { autoAlpha: 0, clipPath: LINEA }, { autoAlpha: 1, duration: 0.9, delay: antes ? 0.2 : 0, ease: "expo.out", keyframes: { clipPath: [LINEA, CUNA, LLENO] }, overwrite: true });
    gsap.fromTo(ficha.children, { x: 40 }, { x: 0, duration: 0.9, delay: 0.2, ease: "expo.out", stagger: 0.05, overwrite: true });
  };
  const st = ScrollTrigger.create({
    trigger: acto, start: "top top", end: "bottom bottom",
    onUpdate: ({ progress }) => activar(Math.min(piezas.length - 1, Math.floor(progress * piezas.length))),
  });
  activar(0);
  nombres.forEach((nombre, n) => nombre.addEventListener("click", () => irA(st.start + ((n + 0.5) / piezas.length) * (st.end - st.start), 1.4)));

  /* La pieza entra con la sección y se va hacia arriba con ella. */
  ScrollTrigger.create({
    trigger: acto, start: "top 45%", end: "bottom top",
    onUpdate: (yo) => {
      const mundo = escena();
      if (!mundo) return;
      mundo.piezas.elegir(actual); // la escena puede llegar tarde: aquí se pone al día
      const y = yo.scroll();
      const salida = clamp(1 - (yo.end - y) / innerHeight);
      mundo.piezas.ver = clamp((y - yo.start) / (innerHeight * 0.45)) * (1 - salida) ** 2 * Number(yo.isActive);
      mundo.piezas.sube = salida;
    },
    onToggle: ({ isActive }) => {
      const mundo = escena();
      if (!isActive && mundo) mundo.piezas.ver = 0;
    },
  });
}

export function experiencias(): void {
  const acto = document.getElementById("experiencias");
  const carril = $("[data-carril]");
  if (!acto || !carril) return;
  const cruce = gsap.fromTo(carril, { x: () => innerWidth * 0.06 }, {
    x: () => -(carril.scrollWidth - innerWidth), ease: "none",
    scrollTrigger: { trigger: acto, start: "top top", end: "bottom bottom", scrub: 0.5, invalidateOnRefresh: true },
  });
  gsap.to($(".carril__titulo", carril)!, {
    opacity: 0, letterSpacing: "0.12em", ease: "none",
    scrollTrigger: { trigger: ".carril__titulo", containerAnimation: cruce, start: "right 46%", end: "right 4%", scrub: true },
  });
  for (const [n, comodidad] of $$(".comodidad", carril).entries()) {
    const marco = $(".comodidad__marco", comodidad)!;
    const textos = $$(".comodidad__nombre, .comodidad__texto", comodidad);
    gsap.fromTo(marco, { clipPath: "polygon(0% 48%, 100% 0%, 100% 100%, 0% 52%)" }, {
      ease: "none", keyframes: { clipPath: ["polygon(0% 48%, 100% 0%, 100% 100%, 0% 52%)", LLENO, LLENO, LLENO, CUNA] },
      scrollTrigger: { trigger: comodidad, containerAnimation: cruce, start: "left right", end: "right left", scrub: true },
    });
    gsap.fromTo($(".comodidad__foto", comodidad)!, { xPercent: -9 }, {
      xPercent: 9, ease: "none",
      scrollTrigger: { trigger: comodidad, containerAnimation: cruce, start: "left right", end: "right left", scrub: true },
    });
    gsap.from(textos, {
      x: 90, opacity: 0, ease: "none", stagger: 0.1,
      scrollTrigger: { trigger: comodidad, containerAnimation: cruce, start: "left 82%", end: "left 48%", scrub: true },
    });
    // Aun sin tocar nada, los marcos respiran.
    gsap.to(comodidad, { y: n % 2 ? 14 : -14, duration: 3.4 + n * 0.5, ease: "sine.inOut", yoyo: true, repeat: -1 });
  }
}

export function laboratorio(): void {
  const acto = document.getElementById("laboratorio");
  const ventana = $("[data-ventana]");
  if (!acto || !ventana) return;
  const filas = $$("[data-material]", acto);
  const nombres = filas.map((fila) => $(".carta__nombre", fila)!);
  let actual = -1;
  let encima = -1;
  const mostrar = (n: number): void => {
    if (n === actual) return;
    const baja = n > actual;
    actual = n;
    nombres.forEach((nombre, k) => gsap.to(nombre, { modifiers: porEscalones, fontWeight: 760 / (1 + Math.abs(k - n) * 2.4) + 90, x: k === n ? 14 : 0, duration: 0.8, ease: "expo.out", overwrite: true }));
    const foto = Object.assign(new Image(), { alt: "", src: filas[n]!.dataset.material! });
    foto.decode().then(() => {
      if (n !== actual) return;
      ventana.append(foto);
      const borde = baja ? "polygon(0% 100%, 100% 100%, 100% 100%, 0% 100%)" : "polygon(0% 0%, 100% 0%, 100% 0%, 0% 0%)";
      gsap.fromTo(foto, { clipPath: borde }, { clipPath: LLENO, duration: 1, ease: "expo.inOut", onComplete: () => {
        while (ventana.firstElementChild && ventana.firstElementChild !== foto) ventana.firstElementChild.remove();
      } });
      gsap.fromTo(foto, { scale: 1.35, yPercent: baja ? 8 : -8 }, { scale: 1.08, yPercent: 0, duration: 6, ease: "power2.out" });
    }).catch(() => undefined);
  };
  const cercana = (): void => {
    const centro = innerHeight * (wide.matches ? 0.5 : 0.66);
    let [mejor, menos] = [0, Infinity];
    filas.forEach((fila, n) => {
      const caja = fila.getBoundingClientRect();
      const lejos = Math.abs(caja.top + caja.height / 2 - centro);
      if (lejos < menos) [mejor, menos] = [n, lejos];
    });
    mostrar(encima >= 0 ? encima : mejor);
  };
  ScrollTrigger.create({ trigger: acto, start: "top 80%", end: "bottom top", onUpdate: cercana, onEnter: cercana });
  if (fine) filas.forEach((fila, n) => {
    fila.addEventListener("pointerenter", () => mostrar((encima = n)));
    fila.addEventListener("pointerleave", () => (encima = -1));
  });
  gsap.fromTo(ventana, { yPercent: 18, rotate: 2.5 }, { yPercent: 0, rotate: 0, ease: "none", scrollTrigger: { trigger: ".carta", start: "top bottom", end: "top 30%", scrub: 0.4 } });
  gsap.fromTo(filas, { opacity: 0, x: -70 }, { opacity: 1, x: 0, ease: "none", stagger: 0.12, scrollTrigger: { trigger: ".carta", start: "top 92%", end: "top 25%", scrub: 0.4 } });
  gsap.to([$(".carta", acto)!, ventana], { opacity: 0, y: -80, ease: "none", scrollTrigger: { trigger: acto, start: "bottom 46%", end: "bottom 6%", scrub: 0.4 } });
}

export function especialistas(): void {
  for (const [n, persona] of $$(".persona").entries()) {
    const marco = $("[data-telar]", persona)!;
    const foto = $(".persona__foto", persona)!;
    gsap.fromTo(marco, { clipPath: LINEA }, { ease: "none", keyframes: { clipPath: [LINEA, n % 2 ? FINAL : CUNA, LLENO] }, scrollTrigger: { trigger: persona, start: "top 96%", end: "top 30%", scrub: 0.5 } });
    gsap.fromTo(marco, { clipPath: LLENO }, { clipPath: "polygon(0% 0%, 100% 0%, 100% 12%, 0% 0%)", ease: "none", immediateRender: false, scrollTrigger: { trigger: marco, start: "bottom 30%", end: "bottom -8%", scrub: 0.4 } });
    gsap.fromTo(foto, { yPercent: -12, scale: 1.12 }, { yPercent: 0, scale: 1, ease: "none", scrollTrigger: { trigger: persona, start: "top bottom", end: "bottom top", scrub: true } });
    gsap.from($$(".persona__datos > *", persona), { x: n % 2 ? 80 : -80, opacity: 0, ease: "none", stagger: 0.12, scrollTrigger: { trigger: $(".persona__datos", persona), start: "top 98%", end: "top 62%", scrub: 0.5 } });
  }
}

/** Se cruza la puerta; al otro lado, las fotos rodean y se arrastran. Devuelve el giro para el visor. */
export function galeria(escena: () => Mundo | null): void {
  const r = recorrido("galeria", 0.5);
  const muro = $("[data-muro]");
  const rueda = $("[data-rueda]");
  if (!r || !muro || !rueda) return;
  const cuadros = $$(".cuadro", rueda);
  const paso = 360 / cuadros.length;
  const estado = { avance: 0, arrastre: 0, impulso: 0, puerta: 0, cerca: 0 };
  let radio = 0;
  let fondo = 0;
  const colocar = (): void => {
    radio = (cuadros[0]!.offsetWidth * 1.1) / (2 * Math.tan((paso / 2) * (Math.PI / 180)));
    fondo = parseFloat(getComputedStyle(muro).perspective) * 0.82;
    cuadros.forEach((cuadro, n) => {
      cuadro.style.transform = `rotateY(${-n * paso}deg) translateZ(${-radio}px)`;
    });
  };
  colocar();
  ScrollTrigger.addEventListener("refreshInit", colocar);

  const titulo = $(".galeria__titulo", r.acto)!;
  partir(titulo);
  r.linea
    .to(titulo, { opacity: 0, letterSpacing: "0.32em", duration: 0.5 }, 0.7)
    .to(estado, { puerta: 1, duration: 1.05, ease: "power2.in", onUpdate: () => escena()?.acercar("galeria", 1 + estado.puerta * 7, clamp((estado.puerta - 0.4) * 1.5, 0, 0.88)) }, 0.5)
    .to(muro, { autoAlpha: 1, duration: 0.35 }, 1.2)
    .fromTo(estado, { cerca: 0 }, { cerca: 1, duration: 0.75, ease: "power2.out" }, 1.12)
    .fromTo(estado, { avance: 0 }, { avance: 250, duration: r.largo - 1.2 }, 1.2);

  /* El nombre de la foto que pasa al frente, abajo y en grande. */
  const pie = $("[data-al-frente]", muro)!;
  let frente = -1;
  const nombrar = (n: number): void => {
    if (n === frente) return;
    frente = n;
    gsap.timeline({ defaults: { overwrite: true } })
      .to(pie, { modifiers: porEscalones, opacity: 0, fontWeight: 1, duration: 0.22 })
      .call(() => void (pie.textContent = $<HTMLImageElement>("img", cuadros[n])!.alt))
      .fromTo(pie, { fontWeight: 900, x: 50 }, { modifiers: porEscalones, fontWeight: 220, x: 0, opacity: 1, duration: 0.9, ease: "expo.out" });
  };

  let activa = false;
  let deriva = 0;
  let agarre = -1;
  let movido = 0;
  ScrollTrigger.create({ trigger: r.acto, start: "top top", end: "bottom top", onToggle: (yo) => (activa = yo.isActive) });
  gsap.ticker.add((_, ms) => {
    if (!activa) return;
    if (agarre < 0) {
      deriva += ms * 0.0022;
      estado.arrastre += estado.impulso;
      estado.impulso *= 0.94;
    }
    const giro = estado.avance + estado.arrastre + deriva;
    rueda.style.transform = `translateZ(${lerp(-radio * 1.6, fondo, estado.cerca)}px) rotateX(${lerp(-14, 0, estado.cerca)}deg) rotateY(${giro}deg)`;
    let [mejor, menos] = [0, 999];
    cuadros.forEach((cuadro, n) => {
      const angulo = Math.abs(((giro - n * paso + 540) % 360 + 360) % 360 - 180);
      cuadro.style.visibility = angulo > 100 ? "hidden" : "";
      if (angulo < menos) [mejor, menos] = [n, angulo];
    });
    if (estado.cerca > 0.6) nombrar(mejor);
  });
  muro.addEventListener("pointerdown", (evento) => {
    [agarre, movido] = [evento.clientX, 0];
  });
  addEventListener("pointermove", (evento) => {
    if (agarre < 0) return;
    const d = evento.clientX - agarre;
    movido += Math.abs(d);
    estado.impulso = -d * 0.045;
    estado.arrastre -= d * 0.045;
    agarre = evento.clientX;
  }, { passive: true });
  for (const fin of ["pointerup", "pointercancel"] as const) addEventListener(fin, () => (agarre = -1));
  // Soltar después de arrastrar no abre la foto.
  muro.addEventListener("click", (evento) => {
    if (movido > 8) evento.stopPropagation();
  }, true);
  /* Con el teclado, la foto enfocada viene al frente. */
  cuadros.forEach((cuadro, n) => $("button", cuadro)!.addEventListener("focus", (evento) => {
    if (!(evento.target as Element).matches(":focus-visible")) return;
    gsap.to(estado, { arrastre: Math.round((estado.avance + deriva) / 360) * 360 + n * paso - estado.avance - deriva, duration: 0.8, ease: "expo.out" });
  }));
}

export function reservas(): void {
  const panel = $("#reservas .cita");
  if (!panel) return;
  // El panel se abre como el resto, pero nunca queda a medias cuando ya se está usando.
  gsap.fromTo(panel, { clipPath: "polygon(0% 42%, 100% 49%, 100% 51%, 0% 58%)", y: 60 }, { clipPath: "polygon(0% 0%, 100% 3%, 100% 97%, 0% 100%)", y: 0, duration: 1.3, ease: "expo.out", scrollTrigger: { trigger: panel, start: "top 78%", toggleActions: "play none none reverse" } });
}

export function opiniones(): void {
  const r = recorrido("opiniones", 0.4);
  if (!r) return;
  const lista = $$(".opinion", r.acto);
  const paso = (r.largo - 0.4) / lista.length;
  gsap.from(partir($(".opiniones__titulo", r.acto)!), { modifiers: porEscalones, opacity: 0, fontWeight: 900, ease: "none", stagger: 0.03, scrollTrigger: { trigger: r.acto, start: "top 60%", end: "top 10%", scrub: 0.4 } });
  lista.forEach((opinion, n) => {
    const palabras = partir($(".opinion__texto", opinion)!, "palabra");
    const autor = $(".opinion__autor", opinion)!;
    const entra = n === 0 ? 0.12 : 0.4 + n * paso;
    const sale = 0.4 + (n + 1) * paso - 0.2;
    r.linea
      .set(opinion, { visibility: "visible" }, entra)
      .fromTo(palabras, { fontWeight: 900, opacity: 0, y: (k: number) => 30 + (k % 3) * 22 }, { modifiers: porEscalones, fontWeight: 330, opacity: 1, y: 0, duration: 0.24, stagger: { amount: 0.2 }, ease: "power2.out" }, entra)
      .fromTo(autor, { opacity: 0, x: -50 }, { opacity: 1, x: 0, duration: 0.16 }, entra + 0.24);
    if (n < lista.length - 1) r.linea
      .to(palabras, { modifiers: porEscalones, fontWeight: 1, opacity: 0, duration: 0.12, stagger: { amount: 0.06 } }, sale)
      .to(autor, { opacity: 0, x: 50, duration: 0.1 }, sale)
      .set(opinion, { visibility: "hidden" }, sale + 0.19);
  });
}

export function pie(): void {
  const letras = $$(".pie__marca .marca b");
  if (!letras.length) return;
  const pesos = [900, 820, 740, 660, 580, 500, 420, 340, 250, 170, 90];
  gsap.fromTo(letras, { fontWeight: 900, yPercent: 60, opacity: 0 }, { modifiers: porEscalones, fontWeight: (n: number) => pesos[n] ?? 90, yPercent: 0, opacity: 1, ease: "none", stagger: 0.09, scrollTrigger: { trigger: "#pie", start: "top 55%", end: "bottom bottom", scrub: 0.5 } });
  gsap.from(".pie__datos > *", { opacity: 0, y: 70, ease: "none", stagger: 0.12, scrollTrigger: { trigger: "#pie", start: "top 80%", end: "top 25%", scrub: 0.4 } });
}
