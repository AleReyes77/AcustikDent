import { PerspectiveCamera, Scene, Texture, WebGLRenderer } from "three";
import { $$, clamp, damp, fine } from "../lib/env.ts";
import { estado } from "../lib/estado.ts";
import { Cuerdas, FORMAS, type Forma } from "./cuerdas.ts";
import { Medios, traerFoto, type Medio } from "./medios.ts";
import { Piezas } from "./piezas.ts";
import { CORTES, crearTelon, encuadre, ORDEN, type Corte } from "./telon.ts";

interface Toma {
  imagen: HTMLImageElement;
  acto: HTMLElement;
  /** Lugar dentro de su sección: la primera entra con la sección, las demás a mitad del recorrido. */
  turno: number;
  de: number;
  corte: Corte;
  foto: string;
  otra: string;
  video: string;
  poster: string;
  sombra: [number, number, number, number];
  foco: [number, number];
  /** Cuánto se corre la foto a la derecha en pantallas anchas, para dejarle sitio al título. */
  corre: number;
  /** Cuánto se separa el sujeto del fondo al mover la cámara. */
  hondo: number;
  desde: number;
  hasta: number;
  zoom: number;
  oscuro: number;
}

export interface Mundo {
  piezas: Piezas;
  medir(): void;
  /** Acerca y oscurece la toma de una sección (para cruzar la puerta de la galería). */
  acercar(id: string, zoom: number, oscuro: number): void;
  alTocar(oir: (nota: number) => void): void;
}

/** Un solo lienzo fijo detrás de toda la página. Devuelve null si el equipo no puede con WebGL. */
export async function crearMundo(lienzo: HTMLCanvasElement): Promise<Mundo | null> {
  let render: WebGLRenderer;
  try {
    render = new WebGLRenderer({ canvas: lienzo, antialias: false, alpha: false, powerPreference: "high-performance", failIfMajorPerformanceCaveat: !import.meta.env.DEV });
  } catch {
    return null;
  }
  render.autoClear = false;
  const escena = new Scene();
  const camara = new PerspectiveCamera(42, 1, 0.1, 60);
  camara.position.z = 9;
  const { malla, u } = crearTelon();
  escena.add(malla);
  const medios = new Medios(render);

  /* Tomas, en el orden de la página. */
  const tomas = $$<HTMLImageElement>("[data-toma]").map((imagen): Toma => {
    const acto = imagen.closest<HTMLElement>(".acto")!;
    const hermanas = $$("[data-toma]", acto);
    const [fx, fy] = getComputedStyle(imagen).objectPosition.split(" ").map((v) => Number.parseFloat(v) / 100);
    return {
      imagen, acto, turno: hermanas.indexOf(imagen), de: hermanas.length,
      corte: (imagen.dataset.toma as Corte) in CORTES ? (imagen.dataset.toma as Corte) : "gota",
      foto: imagen.dataset.poster ?? imagen.getAttribute("src")!, otra: imagen.dataset.otra ?? "",
      video: imagen.dataset.video ?? "", poster: imagen.dataset.poster ?? "",
      sombra: (imagen.dataset.sombra ?? "0 0 0 0").split(" ").map(Number) as Toma["sombra"],
      foco: [fx ?? 0.5, fy ?? 0.5], corre: Number(imagen.dataset.corre ?? 0), hondo: Number(imagen.dataset.hondo ?? 0), desde: 0, hasta: 1, zoom: 1, oscuro: 0,
    };
  });
  const [primera] = tomas;
  if (!primera) return null;

  let ancho = 0;
  let alto = 0;
  let altoPortada = 1;
  // Ni en una pantalla enorme se pintan más de 1,6 millones de puntos por cuadro.
  const plena = Math.min(devicePixelRatio, fine ? 1.35 : 1.6, Math.sqrt(1.6e6 / (innerWidth * innerHeight)));
  let nitidez = plena;
  const medirLienzo = (): void => {
    ancho = innerWidth;
    alto = lienzo.clientHeight || innerHeight;
    render.setPixelRatio(nitidez);
    render.setSize(ancho, alto, false);
    camara.aspect = ancho / alto;
    camara.updateProjectionMatrix();
    u.uAspecto.value = camara.aspect;
  };
  const medir = (): void => {
    if (innerWidth !== ancho || Math.abs((lienzo.clientHeight || innerHeight) - alto) > 1) medirLienzo();
    const vh = innerHeight;
    altoPortada = primera.acto.offsetHeight;
    for (const toma of tomas) {
      const caja = toma.acto.getBoundingClientRect();
      const arriba = caja.top + scrollY;
      if (toma.turno === 0) {
        toma.desde = arriba - vh * 0.92;
        toma.hasta = arriba - vh * 0.06;
      } else {
        const paso = arriba + ((caja.height - vh) * toma.turno) / toma.de;
        toma.desde = paso - vh * 0.2;
        toma.hasta = paso + vh * 0.24;
      }
    }
    primera.desde = primera.hasta = -1;
  };
  medirLienzo();
  medir();

  /* Lo imprescindible primero: la portada. Lo demás llega mientras se lee. */
  medios.pedir(primera.foto);
  await medios.espera(primera.foto);
  const oro = await traerFoto(lienzo.dataset.oro!);
  u.tOro.value = oro;
  const mascaras: Texture[] = await Promise.all(lienzo.dataset.mascaras!.split(" ").map((url) => traerFoto(url)));
  for (const textura of [oro, ...mascaras]) render.initTexture(textura);

  const cuerdas = new Cuerdas(oro);
  escena.add(cuerdas.malla);
  const piezas = new Piezas(
    $$("[data-pieza]").map((e) => ({ foto: e.dataset.pieza!, relieve: e.dataset.relieve ?? "" })),
    mascaras[ORDEN.indexOf("pan-de-oro")]!, oro,
  );
  escena.add(piezas.grupo);

  const poner = (lado: "A" | "B", toma: Toma, medio: Medio, tiempo: number): void => {
    u[`t${lado}`].value = medio.textura;
    encuadre(u[`e${lado}`].value, medio.ancho, medio.alto, camara.aspect, medio.video ? [0.5, 0.5] : toma.foco);
    if (camara.aspect > 1.15) u[`e${lado}`].value.z -= toma.corre * u[`e${lado}`].value.x;
    const [x, y, abajo, w] = toma.sombra;
    let z = abajo;
    if (camara.aspect < 0.8 && toma.corre) {
      // En vertical el título va abajo: la cara sube y lo de abajo se apaga.
      u[`e${lado}`].value.w += 0.2;
      z = 0.92;
    }
    u[`s${lado}`].value.set(x, y, z, w < 0 ? w : w + toma.oscuro);
    u[`uAjuste${lado}`].value.set(toma.zoom, medio.video ? 0 : toma.hondo, tomas.indexOf(toma) * 2.1);
    let mezcla = 0;
    if (toma.otra) {
      const segunda = medios.pedir(toma.otra);
      if (segunda.lista) {
        // Dos fotos del mismo instante que se relevan: la risa sigue. Con el volumen alto, más seguido.
        const vuelta = 3.4 - 1.9 * estado.fuerza;
        const t = (tiempo % (vuelta * 2)) / vuelta;
        mezcla = t < 1 ? clamp((t - 0.72) / 0.28) : 1 - clamp((t - 1.72) / 0.28);
        u[`t${lado}2`].value = segunda.textura;
      }
    }
    if (!mezcla) u[`t${lado}2`].value = medio.textura; // no retener una foto que ya se soltó
    u[`m${lado}`].value = mezcla;
  };

  let notas: (nota: number) => void = () => undefined;
  let antesX = estado.x;
  let pulso = 1;
  let suaveX = 0;
  let suaveY = 0;
  let ultimo = performance.now();
  let lentos = 0;
  let cuadros = 0;
  let fluidos = 0;
  let paciencia = 4;
  let corridos = "";
  const reloj = performance.now();

  function cuadro(ahora: number): void {
    requestAnimationFrame(cuadro);
    const bruto = (ahora - ultimo) / 1000;
    ultimo = ahora;
    const dt = Math.min(bruto, 0.05);
    const tiempo = (ahora - reloj) / 1000;

    /*
     * Si el equipo no llega a 50 cuadros por segundo, baja la nitidez antes que la fluidez. Cuando vuelve
     * a ir suelto, la recupera; si al recuperarla se atasca otra vez, la próxima espera el doble.
     */
    if (bruto < 0.2 && tiempo > 3) {
      cuadros++;
      if (bruto > 0.0205) lentos++;
      if (cuadros === 90) {
        fluidos = lentos < 6 ? fluidos + 1 : 0;
        if (lentos > 40 && nitidez > 0.8) {
          if (nitidez === plena) paciencia *= 2;
          nitidez = Math.max(0.8, nitidez * 0.82);
          medirLienzo();
        } else if (fluidos >= paciencia && nitidez < plena) {
          nitidez = plena;
          fluidos = 0;
          medirLienzo();
        }
        cuadros = lentos = 0;
      }
    }

    const y = scrollY;
    let n = tomas.findLastIndex((toma) => toma.desde <= y);
    if (n < 0) n = 0;
    const b = tomas[n]!;
    let p = n === 0 ? 1 : clamp((y - b.desde) / (b.hasta - b.desde));
    const a = p < 1 && n > 0 ? tomas[n - 1]! : b;
    const medioB = medios.pedir(b.foto, b.video);
    const medioA = a === b ? medioB : medios.pedir(a.foto, a.video);
    // Con lo que viene ya cargado, ninguna transición se queda esperando.
    const cerca = [n - 1, n + 1, n + 2].flatMap((k) => (tomas[k] ? [tomas[k]] : []));
    for (const toma of cerca) medios.pedir(toma.foto, toma.video);
    if (!medioB.lista) p = 0;
    if (p >= 1) p = 0; // terminado el corte, la toma nueva pasa a ser la única
    const unica = p === 0 ? (medioB.lista ? b : a) : a;
    if (unica === b ? medioB.lista : medioA.lista) poner("A", p === 0 ? unica : a, unica === b && p === 0 ? medioB : medioA, tiempo);
    if (p > 0) {
      poner("B", b, medioB, tiempo);
      const corte = CORTES[b.corte];
      u.uForma.value.fromArray(corte.forma);
      u.uTela.value.fromArray(corte.tela);
      u.uOro.value = corte.oro;
    } else u.tB.value = u.tB2.value = u.tA.value;
    u.tM.value = mascaras[ORDEN.indexOf(b.corte)]!;
    u.uP.value = p;
    u.uT.value = tiempo;

    /* Lo que hay que tener abierto y lo que hay que correr. */
    const vistas = new Set([b.video, a.video].filter(Boolean));
    if (n === 0) vistas.add(lienzo.dataset.agua!);
    const clave = [...vistas].sort().join();
    if (clave !== corridos) {
      corridos = clave;
      medios.corren(vistas);
    }
    if (cuadros === 0) {
      const usadas = new Set([a, b, ...cerca].flatMap((t) => [t.video || t.foto, t.otra]));
      if (n < 3) usadas.add(lienzo.dataset.agua!);
      else [u.uEncima.value, u.tEncima.value] = [0, oro];
      medios.soltarMenos(usadas);
    }

    /* El agua cae sobre la portada: es un video real, sumado como luz. */
    const enPortada = clamp(1 - y / (altoPortada * 0.75));
    if (enPortada > 0 && tiempo > 0.6) {
      const agua = medios.pedir(lienzo.dataset.aguaFoto!, lienzo.dataset.agua);
      if (agua.video) {
        u.tEncima.value = agua.textura;
        encuadre(u.eEncima.value, agua.ancho, agua.alto, camara.aspect, [0.5, 0.5]);
        u.uEncima.value = damp(u.uEncima.value, 0.62 * enPortada, 2, dt);
      }
    } else {
      u.uEncima.value = damp(u.uEncima.value, 0, 6, dt);
      if (u.uEncima.value < 0.004) [u.uEncima.value, u.tEncima.value] = [0, oro];
    }

    /* Cuerdas: arpa al principio, túnel al cambiar de sección, línea al final. */
    const seccion = (p > 0.5 || p === 0 ? b : a).acto;
    let forma = (seccion.dataset.cuerdas ?? "nada") as Forma | "nada";
    let ver: number = FORMAS.includes(forma as Forma) ? 0.9 : 0;
    if (n === 0) ver *= (0.35 + 0.65 * enPortada) * (camara.aspect < 0.8 ? 0.42 : 1);
    if (forma === "linea") ver *= 0.42;
    if (p > 0 && b.turno === 0) {
      forma = "tunel";
      ver = 0.85 * Math.sin(Math.PI * p);
    }
    pulso = damp(pulso, 0, 0.9, dt);
    estado.fuerza = clamp(0.34 * enPortada + 0.08 * estado.volumen + pulso * 0.6);
    u.uVol.value = estado.fuerza;
    cuerdas.cuadro(dt, tiempo, estado.fuerza, camara.aspect, forma, ver);
    if (n === 0 && antesX !== estado.x) {
      const tocadas = cuerdas.tocar(antesX, estado.x, estado.y, camara);
      if (tocadas.length) notas(tocadas[0]!);
    }
    antesX = estado.x;

    suaveX = damp(suaveX, fine ? estado.x : Math.sin(tiempo * 0.4) * 0.7, 3, dt);
    suaveY = damp(suaveY, fine ? estado.y : Math.cos(tiempo * 0.33) * 0.7, 3, dt);
    u.uRaton.value.set(suaveX, suaveY);
    camara.position.x = suaveX * 0.35;
    camara.position.y = -suaveY * 0.22;
    camara.lookAt(0, 0, 0);
    piezas.cuadro(dt, tiempo, camara.aspect);
    render.render(escena, camara);
  }
  cuerdas.golpe();
  requestAnimationFrame(cuadro);

  let espera = 0;
  addEventListener("resize", () => {
    clearTimeout(espera);
    espera = window.setTimeout(medir, 120);
  });
  lienzo.addEventListener("webglcontextlost", () => document.documentElement.classList.remove("gl"));

  return {
    piezas,
    medir,
    acercar(id, zoom, oscuro) {
      const toma = tomas.find((t) => t.acto.id === id);
      if (toma) [toma.zoom, toma.oscuro] = [zoom, oscuro];
    },
    alTocar(oir) {
      notas = oir;
    },
  };
}
