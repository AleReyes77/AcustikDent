import { LinearFilter, LinearMipmapLinearFilter, NoColorSpace, Texture, VideoTexture, type WebGLRenderer } from "three";

/** Una foto o una grabación dentro de la escena. */
export interface Medio {
  textura: Texture;
  ancho: number;
  alto: number;
  lista: boolean;
  video: boolean;
}

const ahorra = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData === true;

export async function traerFoto(url: string, mipmaps = true): Promise<Texture<ImageBitmap>> {
  const respuesta = await fetch(url);
  if (!respuesta.ok) throw new Error(`${url}: ${respuesta.status}`);
  const mapa = await createImageBitmap(await respuesta.blob(), { premultiplyAlpha: "none", colorSpaceConversion: "none" });
  const textura = new Texture(mapa);
  textura.flipY = false; // la fila cero es la de arriba, igual en la foto y en el video
  textura.colorSpace = NoColorSpace; // el lienzo sale tal como está la foto, sin convertir color
  textura.generateMipmaps = mipmaps;
  textura.minFilter = mipmaps ? LinearMipmapLinearFilter : LinearFilter;
  textura.needsUpdate = true;
  return textura;
}

/** Guarda lo que está cerca en la página y suelta lo que quedó lejos. */
export class Medios {
  private readonly guardados = new Map<string, Medio & { elemento?: HTMLVideoElement; pedido: Promise<void> }>();
  private readonly render: WebGLRenderer;

  constructor(render: WebGLRenderer) {
    this.render = render;
  }

  pedir(url: string, video = ""): Medio {
    const clave = video || url;
    const antes = this.guardados.get(clave);
    if (antes) return antes;
    const medio = { textura: new Texture(), ancho: 16, alto: 9, lista: false, video: false, pedido: Promise.resolve() } as Medio & {
      elemento?: HTMLVideoElement;
      pedido: Promise<void>;
    };
    medio.pedido = traerFoto(url, !video).then((textura) => {
      if (this.guardados.get(clave) !== medio) return textura.dispose();
      if (!medio.video) {
        medio.textura = textura;
        medio.ancho = textura.image.width;
        medio.alto = textura.image.height;
        this.render.initTexture(textura); // sube ya, no en mitad de una transición
      }
      medio.lista = true;
    }).catch(() => {
      this.guardados.delete(clave); // se vuelve a pedir la próxima vez
    });
    if (video && !ahorra) medio.elemento = this.grabar(video, medio);
    this.guardados.set(clave, medio);
    return medio;
  }

  espera(url: string): Promise<void> {
    return this.guardados.get(url)?.pedido ?? Promise.resolve();
  }

  /** Solo corren los videos que se ven. */
  corren(claves: Set<string>): void {
    for (const [clave, { elemento }] of this.guardados) {
      if (!elemento) continue;
      if (claves.has(clave)) {
        if (elemento.paused) void elemento.play().catch(() => undefined);
      } else if (!elemento.paused) elemento.pause();
    }
  }

  soltarMenos(claves: Set<string>): void {
    for (const [clave, medio] of this.guardados) {
      if (claves.has(clave) || !medio.lista) continue;
      medio.textura.dispose();
      if (medio.elemento) {
        medio.elemento.pause();
        medio.elemento.removeAttribute("src");
        medio.elemento.load();
      }
      this.guardados.delete(clave);
    }
  }

  private grabar(src: string, medio: Medio): HTMLVideoElement {
    const elemento = document.createElement("video");
    elemento.muted = elemento.loop = elemento.playsInline = true;
    elemento.preload = "auto";
    elemento.src = src;
    const relevar = (): void => {
      const textura = new VideoTexture(elemento);
      textura.flipY = false;
      textura.colorSpace = NoColorSpace;
      textura.needsUpdate = true;
      medio.textura.dispose();
      Object.assign(medio, { textura, ancho: elemento.videoWidth, alto: elemento.videoHeight, video: true, lista: true });
    };
    if ("requestVideoFrameCallback" in elemento) elemento.requestVideoFrameCallback(relevar);
    else (elemento as HTMLVideoElement).addEventListener("timeupdate", relevar, { once: true });
    return elemento;
  }
}
