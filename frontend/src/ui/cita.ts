import { $, $$, calm } from "../lib/env.ts";
import { claveMes, peso, renglones, semanas, type Precio } from "../lib/agenda.ts";
import { gsap, porEscalones } from "./scroll.ts";
import { decirHora } from "./marco.ts";

interface Hora {
  inicio: string;
  hora: string;
  con: string[];
}
type Errores = Record<string, string[]>;

const nombreMes = new Intl.DateTimeFormat("es-NI", { month: "long", year: "numeric", timeZone: "UTC" });
const nombreDia = new Intl.DateTimeFormat("es-NI", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
const deFecha = (fecha: string): Date => new Date(`${fecha}T12:00:00Z`);

/** El formulario de citas: calendario, horas libres, cupón y envío, siempre contra la agenda real. */
export function cita(form: HTMLFormElement): void {
  const campo = <T extends HTMLElement = HTMLInputElement>(nombre: string): T => form.elements.namedItem(nombre) as unknown as T;
  const tratamiento = campo<HTMLSelectElement>("tratamiento");
  const especialista = campo<HTMLSelectElement>("especialista");
  const dias = $("[data-dias]", form)!;
  const lista = $("[data-horas-lista]", form)!;
  const titulo = $("[data-horas-titulo]", form)!;
  const resumen = $("[data-resumen]", form)!;
  const precio = $(".resumen__precio", form)!;
  const [antes, despues] = $$<HTMLButtonElement>("[data-mes-paso]", form) as [HTMLButtonElement, HTMLButtonElement];
  const enviar = $<HTMLButtonElement>("button[type=submit]", form)!;
  const hoy = new Date(new Date().toLocaleString("en-US", { timeZone: "America/Managua" }));
  const ultimo = new Date(hoy.getTime() + Number(form.dataset.agenda) * 86_400_000);
  let mes = new Date(hoy.getFullYear(), hoy.getMonth(), 1);
  let fecha = "";
  let elegida: Hora | undefined;
  let turno = 0; // solo cuenta la última respuesta: las que llegan tarde se descartan

  const envio = campo("envio");
  envio.value ||= crypto.randomUUID();

  const pedir = async <T>(url: string, datos: Record<string, string>): Promise<T | null> => {
    const consulta = new URLSearchParams({ tratamiento: tratamiento.value, especialista: especialista.value, ...datos });
    const respuesta = await fetch(`${url}?${consulta}`, { headers: { Accept: "application/json" } }).catch(() => null);
    return respuesta && (respuesta.ok || respuesta.status === 400) ? ((await respuesta.json()) as T) : null;
  };

  const mostrarErrores = (errores: Errores): void => {
    for (const hueco of $$("[data-error]", form)) {
      const nombre = hueco.dataset.error!;
      hueco.textContent = errores[nombre]?.[0] ?? "";
      const entrada = form.elements.namedItem(nombre);
      if (entrada instanceof HTMLInputElement) {
        entrada.ariaInvalid = errores[nombre] ? "true" : null;
        if (hueco.id === "") hueco.id = `error-${nombre}-${form.closest("section")?.id ?? "hoja"}`;
        entrada.setAttribute("aria-describedby", hueco.id);
      }
    }
  };
  const avisar = (texto: string): void => mostrarErrores({ __all__: [texto] });

  const contar = (): void => {
    const nombre = tratamiento.selectedOptions[0]!.text;
    if (!elegida) resumen.textContent = fecha ? `${nombre}, el ${nombreDia.format(deFecha(fecha)).replace(",", "")}. Falta la hora.` : `${nombre}. Elige un día y una hora.`;
    else {
      const con = especialista.value ? especialista.selectedOptions[0]!.text : elegida.con[0];
      const texto = `${nombre} con ${con}, el ${decirHora(elegida.inicio)}.`;
      resumen.textContent = texto;
    }
    if (!calm) gsap.fromTo(resumen, { fontWeight: 900 }, { modifiers: porEscalones, fontWeight: 400, duration: 0.8, ease: "expo.out", overwrite: true });
  };
  const cobrar = (datos: Precio): void => {
    precio.replaceChildren(...renglones(datos).map(([que, cuanto]) => {
      const renglon = document.createElement("div");
      if (que === "Total") renglon.className = "total";
      renglon.append(Object.assign(document.createElement("dt"), { textContent: que }), Object.assign(document.createElement("dd"), { textContent: cuanto }));
      return renglon;
    }));
  };

  /* --- Calendario --- */
  async function verMes(): Promise<void> {
    const mio = ++turno;
    const [anio, numero] = [mes.getFullYear(), mes.getMonth()];
    $("[data-mes-nombre]", form)!.textContent = nombreMes.format(new Date(Date.UTC(anio, numero, 1))).replace(" de ", " ");
    antes.disabled = claveMes(anio, numero) <= claveMes(hoy.getFullYear(), hoy.getMonth());
    despues.disabled = claveMes(anio, numero) >= claveMes(ultimo.getFullYear(), ultimo.getMonth());
    const datos = await pedir<{ dias?: Record<string, number> }>(form.dataset.calendario!, { mes: claveMes(anio, numero) });
    if (mio !== turno) return;
    if (!datos?.dias) return avisar("No pudimos leer la agenda. Revisa tu conexión y vuelve a intentarlo.");
    const libres = datos.dias;
    dias.replaceChildren(...semanas(anio, numero).map((dia) => {
      if (!dia) return document.createElement("span");
      const boton = document.createElement("button");
      const cuantas = libres[dia] ?? 0;
      Object.assign(boton, { type: "button", className: "dia", textContent: String(Number(dia.slice(8))), disabled: cuantas === 0 });
      boton.dataset.dia = dia;
      boton.dataset.peso = String(peso(cuantas));
      boton.ariaPressed = String(dia === fecha);
      boton.ariaLabel = `${nombreDia.format(deFecha(dia))}, ${cuantas ? `${cuantas} ${cuantas === 1 ? "hora libre" : "horas libres"}` : "sin horas"}`;
      return boton;
    }));
    if (!calm) gsap.fromTo($$(".dia", dias), { opacity: 0, y: 14 }, { opacity: (_: number, dia: HTMLButtonElement) => (dia.disabled ? 0.4 : 1), y: 0, duration: 0.5, ease: "power3.out", stagger: 0.012, clearProps: "all" });
    if (!Object.values(libres).some(Boolean) && !despues.disabled && !fecha) {
      mes = new Date(anio, numero + 1, 1); // este mes ya se llenó: se pasa solo al siguiente
      void verMes();
    }
  }

  async function verHoras(dia: string): Promise<void> {
    fecha = dia;
    elegida = undefined;
    for (const boton of $$("[data-dia]", dias)) boton.ariaPressed = String(boton.dataset.dia === dia);
    contar();
    titulo.textContent = "Buscando horas";
    const datos = await pedir<{ horas?: Hora[]; precio: Precio }>(form.dataset.horas!, { fecha: dia });
    if (fecha !== dia) return;
    if (!datos?.horas) return avisar("No pudimos leer las horas. Vuelve a tocar el día.");
    mostrarErrores({});
    titulo.textContent = datos.horas.length ? `El ${nombreDia.format(deFecha(dia)).replace(",", "")}` : "Ese día ya se llenó. Prueba con otro.";
    lista.replaceChildren(...datos.horas.map((hora) => {
      const etiqueta = document.createElement("label");
      etiqueta.className = "hora";
      const radio = Object.assign(document.createElement("input"), { type: "radio", name: "inicio", value: hora.inicio });
      radio.addEventListener("change", () => {
        elegida = hora;
        contar();
      });
      etiqueta.append(radio, Object.assign(document.createElement("span"), { textContent: hora.hora }));
      return etiqueta;
    }));
    if (!calm) gsap.fromTo(lista.children, { opacity: 0, x: -16 }, { opacity: 1, x: 0, duration: 0.45, ease: "power3.out", stagger: 0.025 });
    if (campo("cupon").value) void aplicar();
    else cobrar(datos.precio);
  }

  async function aplicar(): Promise<void> {
    const datos = await pedir<Precio & { errores?: Errores }>(form.dataset.cotizar!, { fecha, cupon: campo("cupon").value.trim() });
    if (!datos) return avisar("Demasiados intentos. Espera un minuto y vuelve a probar.");
    mostrarErrores(datos.errores ?? {});
    if (!datos.errores) cobrar(datos);
  }

  const empezar = (): void => {
    // Cada especialista atiende lo suyo: se ocultan los que no hacen ese tratamiento.
    for (const opcion of especialista.options) {
      const sirve = !opcion.value || (opcion.dataset.atiende ?? "").split(" ").includes(tratamiento.value);
      opcion.hidden = opcion.disabled = !sirve;
      if (!sirve && opcion.selected) especialista.value = "";
    }
    [fecha, elegida] = ["", undefined];
    lista.replaceChildren();
    precio.replaceChildren();
    titulo.textContent = "Elige un día";
    contar();
    void verMes();
  };

  tratamiento.addEventListener("change", empezar);
  especialista.addEventListener("change", empezar);
  for (const boton of [antes, despues]) boton.addEventListener("click", () => {
    mes = new Date(mes.getFullYear(), mes.getMonth() + Number(boton.dataset.mesPaso), 1);
    void verMes();
  });
  dias.addEventListener("click", (evento) => {
    const boton = (evento.target as Element).closest<HTMLButtonElement>("[data-dia]");
    if (boton && !boton.disabled) void verHoras(boton.dataset.dia!);
  });
  dias.addEventListener("keydown", (evento) => {
    const paso = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 7, ArrowUp: -7 }[evento.key];
    const libres = $$<HTMLButtonElement>("[data-dia]", dias);
    const aqui = libres.indexOf(document.activeElement as HTMLButtonElement);
    if (!paso || aqui < 0) return;
    evento.preventDefault();
    for (let n = aqui + paso; n >= 0 && n < libres.length; n += paso) if (!libres[n]!.disabled) return libres[n]!.focus();
  });
  $("[data-aplicar]", form)!.addEventListener("click", () => void aplicar());

  form.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    if (enviar.ariaBusy === "true") return;
    enviar.ariaBusy = "true";
    enviar.textContent = "Guardando tu cita";
    const respuesta = await fetch(form.action, { method: "POST", headers: { Accept: "application/json" }, body: new FormData(form) }).catch(() => null);
    const datos = respuesta?.headers.get("Content-Type")?.includes("json") ? ((await respuesta.json()) as { enlace?: string; errores?: Errores }) : null;
    if (datos?.enlace) return void location.assign(datos.enlace);
    enviar.ariaBusy = null;
    enviar.textContent = "Reservar cita";
    if (!datos) return avisar(respuesta?.status === 429 ? "Hiciste muchos intentos seguidos. Espera unos minutos." : "No se pudo guardar. Revisa tu conexión y vuelve a intentarlo.");
    const { envio: _, ...errores } = datos.errores ?? {};
    mostrarErrores(errores);
    if (respuesta!.status === 409 && fecha) {
      await verHoras(fecha); // alguien se adelantó: se muestran las horas que quedan
      mostrarErrores(errores);
    }
    const primero = Object.keys(errores)[0];
    const foco = primero && form.elements.namedItem(primero);
    if (foco instanceof HTMLElement) foco.focus();
    else $(`[data-error="${primero}"]`, form)?.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
  });

  form.addEventListener("elegir", (evento) => {
    const { tratamiento: que, especialista: quien } = (evento as CustomEvent<{ tratamiento?: string; especialista?: string }>).detail;
    if (quien !== undefined) {
      const opcion = [...especialista.options].find((o) => o.value === quien);
      const atiende = (opcion?.dataset.atiende ?? "").trim().split(" ");
      if (!atiende.includes(tratamiento.value)) tratamiento.value = atiende[0]!;
      especialista.value = quien;
    }
    if (que) tratamiento.value = que;
    empezar();
  });

  // Desde un enlace de especialista, se elige algo que esa persona atienda.
  const pedido = $<HTMLOptionElement>("option:checked", especialista)!;
  if (pedido.value) form.dispatchEvent(new CustomEvent("elegir", { detail: { especialista: pedido.value } }));
  else empezar();
}
