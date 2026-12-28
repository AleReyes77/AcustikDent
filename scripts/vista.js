/**
 * Go Live solo entrega archivos: no ejecuta Django. Este guion responde en su lugar, con las horas
 * y los precios que `npm run vista` guardó en datos.json. No forma parte del sitio publicado.
 */
const pedir = window.fetch.bind(window);
const guardado = pedir("/datos.json").then((respuesta) => respuesta.json());
const responder = (cuerpo, estado = 200) =>
  new Response(JSON.stringify(cuerpo), { status: estado, headers: { "Content-Type": "application/json" } });
const AVISO = "Esta es la vista de Go Live y no guarda nada. Para reservar de verdad, abre el proyecto con F5.";

const ahora = () => new Date(Date.now() - 6 * 3_600_000).toISOString(); // la hora de Nicaragua, sin horario de verano
const AVISO_MINIMO = 3 * 3_600_000;

/** Las horas libres de un día y con quién, sin las que ya pasaron desde que se guardó la copia. */
function horas(datos, slug, especialista, dia) {
  const minimo = new Date(Date.now() - 6 * 3_600_000 + AVISO_MINIMO).toISOString().slice(0, 16);
  const todas = new Map();
  for (const [quien, agenda] of Object.entries(datos.tratamientos[slug].horas)) {
    if (especialista && quien !== especialista) continue;
    for (const hora of agenda[dia] ?? []) {
      if (`${dia}T${hora}` < minimo) continue;
      todas.set(hora, [...(todas.get(hora) ?? []), datos.especialistas[quien]]);
    }
  }
  return [...todas].sort(([a], [b]) => a.localeCompare(b)).map(([hora, con]) => ({ inicio: `${dia}T${hora}:00-06:00`, hora, con }));
}

/** La misma cuenta que hace apps/citas/precios.py. */
function precio(datos, slug, dia) {
  const base = datos.tratamientos[slug].precio;
  const [, , temporada = "", factor = 1] = datos.temporadas.find(([desde, hasta]) => dia >= desde && dia <= hasta) ?? [];
  const total = Math.round(base * factor * 100) / 100;
  return { base, temporada, ajuste: Math.round((total - base) * 100) / 100, cupon: "", descuento: 0, total };
}

const diasDelMes = (mes) => {
  const [anio, numero] = mes.split("-").map(Number);
  return Array.from({ length: new Date(anio, numero, 0).getDate() }, (_, n) => `${mes}-${String(n + 1).padStart(2, "0")}`);
};

window.fetch = async (entrada, opciones) => {
  const url = new URL(entrada instanceof Request ? entrada.url : entrada, location.href);
  const [, api, recurso] = url.pathname.split("/");
  if (opciones?.method === "POST") return responder({ errores: { __all__: [AVISO] } }, 503);
  if (api !== "api") return pedir(entrada, opciones);
  const datos = await guardado;
  const dato = (nombre) => url.searchParams.get(nombre) ?? "";
  const [slug, quien, fecha] = [dato("tratamiento"), dato("especialista"), dato("fecha") || ahora().slice(0, 10)];
  if (recurso === "calendario") return responder({ dias: Object.fromEntries(diasDelMes(dato("mes")).map((dia) => [dia, horas(datos, slug, quien, dia).length])) });
  if (recurso === "horas") return responder({ horas: horas(datos, slug, quien, fecha), precio: precio(datos, slug, fecha) });
  if (recurso === "cotizar") return dato("cupon") ? responder({ errores: { cupon: ["Los cupones se comprueban en el sitio completo: ábrelo con F5."] } }, 400) : responder(precio(datos, slug, fecha));
  const proximas = {};
  for (const [nombre, { horas: agendas }] of Object.entries(datos.tratamientos)) {
    const dias = [...new Set(Object.values(agendas).flatMap(Object.keys))].sort();
    proximas[nombre] = dias.flatMap((dia) => horas(datos, nombre, "", dia))[0]?.inicio ?? null;
  }
  return responder({ proximas });
};

/* Django elige el tratamiento que pide la dirección; aquí lo hace el guion, antes que la interfaz. */
for (const [nombre, valor] of new URLSearchParams(location.search)) {
  const lista = document.querySelector(`[data-cita] select[name="${CSS.escape(nombre)}"]`);
  if (lista && [...lista.options].some((opcion) => opcion.value === valor)) lista.value = valor;
}

/* Los demás formularios (cuenta, buscar cita) avisan en lugar de enviar. */
for (const form of document.querySelectorAll('form[method="post"]:not([data-cita])')) {
  form.addEventListener("submit", (evento) => {
    evento.preventDefault();
    evento.stopImmediatePropagation();
    const aviso = form.querySelector("[data-vista]") ?? form.appendChild(Object.assign(document.createElement("p"), { className: "error" }));
    aviso.dataset.vista = "";
    aviso.setAttribute("role", "alert");
    aviso.textContent = AVISO;
  }, true);
}
