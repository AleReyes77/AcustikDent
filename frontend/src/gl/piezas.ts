import { AdditiveBlending, Group, Mesh, PlaneGeometry, ShaderMaterial, Vector4, type Texture } from "three";
import { clamp, damp } from "../lib/env.ts";
import { estado } from "../lib/estado.ts";
import { traerFoto } from "./medios.ts";
import { encuadre } from "./telon.ts";

const vertice = /* glsl */ `
uniform sampler2D tRelieve;
uniform float uVer, uT, uHay;
varying vec2 vUv;
void main() {
  vUv = vec2(uv.x, 1.0 - uv.y);
  float alto = texture2D(tRelieve, vUv).r * uHay;
  vec3 p = position;
  p.z += alto * 0.62 - 0.1;
  p.z += 0.5 * (1.0 - uVer) * sin(uv.x * 9.0 + uv.y * 7.0 + uT);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
}`;

const fragmento = /* glsl */ `
uniform sampler2D tFoto, tM, tOro;
uniform vec4 uEncuadre;
uniform float uVer, uT;
varying vec2 vUv;
void main() {
  vec3 c = texture2D(tFoto, vUv * uEncuadre.xy + uEncuadre.zw).rgb;
  float luz = dot(c, vec3(0.333));
  c *= smoothstep(0.03, 0.2, luz);
  vec2 orilla = smoothstep(vec2(0.0), vec2(0.14), vUv) * smoothstep(vec2(1.0), vec2(0.86), vUv);
  float m = texture2D(tM, vUv).r;
  float e = uVer * 1.5 - 0.25;
  float esta = smoothstep(m - 0.18, m + 0.18, e);
  float filo = (1.0 - smoothstep(0.0, 0.3, abs(m - e))) * (1.0 - uVer) * 2.2;
  vec3 oro = texture2D(tOro, vUv * 0.8).rgb;
  // Una luz cálida pasa despacio por encima, como al girar la pieza en la mano.
  float barrido = smoothstep(0.24, 0.0, abs(vUv.x + vUv.y * 0.5 - fract(uT * 0.085) * 2.6 + 0.5));
  c += c * oro * barrido * 1.15;
  c = c * esta + oro * filo * luz * 1.6;
  gl_FragColor = vec4(c * orilla.x * orilla.y, 1.0);
}`;

interface Pieza {
  malla: Mesh<PlaneGeometry, ShaderMaterial>;
  pedida: boolean;
  lista: boolean;
  ver: number;
}

/** Las piezas de cada tratamiento: fotos con relieve que giran en el aire. */
export class Piezas {
  readonly grupo = new Group();
  /** Cuánto se ve el conjunto: lo mueve la sección. */
  ver = 0;
  /** Desplazamiento vertical en alturas de pantalla. */
  sube = 0;
  private readonly piezas: Pieza[];
  private readonly fuentes: { foto: string; relieve: string }[];
  private actual = 0;

  constructor(fuentes: { foto: string; relieve: string }[], mascara: Texture, oro: Texture) {
    this.fuentes = fuentes;
    const geometria = new PlaneGeometry(3, 2, 90, 60);
    this.piezas = fuentes.map(() => {
      const malla = new Mesh(geometria, new ShaderMaterial({
        uniforms: {
          tFoto: { value: null }, tRelieve: { value: null }, tM: { value: mascara }, tOro: { value: oro },
          uEncuadre: { value: new Vector4(1, 1, 0, 0) }, uVer: { value: 0 }, uT: { value: 0 }, uHay: { value: 0 },
        },
        vertexShader: vertice, fragmentShader: fragmento,
        blending: AdditiveBlending, transparent: true, depthTest: false, depthWrite: false,
      }));
      malla.visible = false;
      this.grupo.add(malla);
      return { malla, pedida: false, lista: false, ver: 0 };
    });
  }

  elegir(n: number): void {
    this.actual = n;
    for (const cual of [n, n + 1, n - 1]) this.pedir(cual);
  }

  private pedir(n: number): void {
    const pieza = this.piezas[n];
    const fuente = this.fuentes[n];
    if (!pieza || !fuente || pieza.pedida) return;
    pieza.pedida = true;
    const u = pieza.malla.material.uniforms;
    void traerFoto(fuente.foto).then(async (foto) => {
      u.tFoto!.value = foto;
      encuadre(u.uEncuadre!.value, foto.image.width, foto.image.height, 1.5, [0.5, 0.5]);
      if (fuente.relieve) {
        u.tRelieve!.value = await traerFoto(fuente.relieve, false);
        u.uHay!.value = 1;
      }
      pieza.lista = true;
    }).catch(() => {
      pieza.pedida = false;
    });
  }

  cuadro(dt: number, tiempo: number, aspecto: number): void {
    this.grupo.visible = this.ver > 0.002;
    if (!this.grupo.visible) return;
    // En pantalla ancha la pieza va al centro derecha; en teléfono, arriba.
    const ancha = aspecto > 1;
    const escala = ancha ? clamp(aspecto * 0.86, 1.05, 1.62) : clamp(aspecto * 2.25, 0.95, 1.5);
    this.grupo.position.set(ancha ? aspecto * 0.42 : 0, (ancha ? 0.72 : 1.35) + this.sube * 6.5, 0);
    this.grupo.scale.setScalar(escala);
    this.piezas.forEach((pieza, n) => {
      const meta = n === this.actual && pieza.lista ? this.ver : 0;
      pieza.ver = damp(pieza.ver, meta, meta ? 2.6 : 5, dt);
      const { malla } = pieza;
      malla.visible = pieza.ver > 0.01;
      if (!malla.visible) return;
      const u = malla.material.uniforms;
      u.uVer!.value = pieza.ver;
      u.uT!.value = tiempo;
      const sale = 1 - pieza.ver;
      malla.rotation.y = Math.sin(tiempo * 0.42) * 0.42 + estado.x * 0.3 + sale * (n === this.actual ? 0.9 : -0.9);
      malla.rotation.x = Math.sin(tiempo * 0.31 + 1) * 0.16 + estado.y * 0.18;
      malla.rotation.z = Math.sin(tiempo * 0.23) * 0.05;
      malla.position.set(0, Math.sin(tiempo * 0.6) * 0.06, sale * -1.6);
    });
  }
}
