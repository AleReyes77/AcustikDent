import { AdditiveBlending, BufferAttribute, BufferGeometry, DoubleSide, Mesh, ShaderMaterial, Vector3, type PerspectiveCamera, type Texture } from "three";
import { damp } from "../lib/env.ts";

const N = 56;
const TRAMOS = 44;
/** Cómo se acomodan las cuerdas. El orden es el mismo que en el shader. */
export const FORMAS = ["arpa", "plano", "orbita", "tunel", "linea"] as const;
export type Forma = (typeof FORMAS)[number];

const vertice = /* glsl */ `
attribute vec3 position3; // cuerda (0..1), avance (0..1), lado (-1 o 1)
uniform float uT, uVol, uVer, uAspecto, uPeso[5], uPulso[${N}];
varying vec3 vDato;
const float PI = 3.14159265;

vec3 forma(float id, float t) {
  float azar = fract(sin(id * 91.7) * 43758.5);
  float ancho = min(uAspecto, 1.9);
  vec3 p = vec3(0.0);
  if (uPeso[0] > 0.001) { // arpa: abanico frente a la cámara
    vec3 abajo = vec3(mix(-1.3, 4.6, id) * ancho * 0.72, -4.2, mix(2.6, -1.6, id));
    vec3 arriba = vec3(mix(-3.4, 3.1, id) * ancho * 0.72, 4.4, mix(-0.4, -3.2, id));
    p += uPeso[0] * mix(abajo, arriba, t);
  }
  if (uPeso[1] > 0.001) p += uPeso[1] * vec3((t - 0.5) * 19.0, (id - 0.5) * 7.6, -2.0 + 2.6 * sin(id * 9.0 + uT * 0.2));
  if (uPeso[2] > 0.001) {
    float a = t * 2.0 * PI + uT * (0.1 + 0.12 * azar);
    float r = 2.6 + id * 2.4;
    p += uPeso[2] * vec3(cos(a) * r, sin(a) * r * 0.42 + sin(a + id * 4.0) * 0.5, sin(a) * r * 0.7 - 1.0);
  }
  if (uPeso[3] > 0.001) {
    float a = id * 2.0 * PI + 0.25 * sin(uT * 0.3) + t * 0.9;
    float r = 1.9 + azar * 1.9;
    p += uPeso[3] * vec3(cos(a) * r * 1.35, sin(a) * r, 8.4 - t * 34.0);
  }
  if (uPeso[4] > 0.001) p += uPeso[4] * vec3((t - 0.5) * 19.0, -0.3 + (id - 0.5) * 2.1, (azar - 0.5) * 3.0);
  return p;
}

vec3 punto(float id, float t) {
  vec3 p = forma(id, t);
  float vientre = sin(PI * t);
  float pulso = uPulso[int(id * ${(N - 1).toFixed(1)} + 0.5)];
  float ruido = 0.1 * uVol + 0.24 * pulso;
  float golpe = vientre * ruido * sin(uT * (26.0 + id * 14.0) + id * 40.0);
  float mece = 0.06 * sin(uT * 0.7 + id * 11.0 + t * 3.0) * vientre;
  p.x += (golpe + mece) * (uPeso[0] + 0.3 * uPeso[3]);
  p.y += (golpe + mece) * (1.0 - uPeso[0]);
  return p;
}

void main() {
  float id = position3.x, t = position3.y;
  vec4 aqui = modelViewMatrix * vec4(punto(id, t), 1.0);
  vec4 luego = modelViewMatrix * vec4(punto(id, t + 0.02), 1.0);
  vec2 va = normalize(luego.xy / max(0.1, -luego.z) - aqui.xy / max(0.1, -aqui.z) + 1e-6);
  float pulso = uPulso[int(id * ${(N - 1).toFixed(1)} + 0.5)];
  aqui.xy += vec2(-va.y, va.x) * position3.z * (0.006 + 0.0011 * -aqui.z + 0.012 * pulso);
  vDato = vec3(id, t, pulso);
  gl_Position = projectionMatrix * aqui;
}`;

const fragmento = /* glsl */ `
uniform sampler2D tOro;
uniform float uT, uVer, uFalda;
varying vec3 vDato;
void main() {
  vec3 oro = texture2D(tOro, vec2(vDato.y * 1.6 + vDato.x * 3.1, vDato.x)).rgb;
  float brillo = 0.34 + 0.95 * pow(0.5 + 0.5 * sin(vDato.y * 9.0 - uT * 0.9 + vDato.x * 17.0), 5.0);
  // En el arpa, las cuerdas se apagan abajo para dejar leer el texto.
  float puntas = mix(smoothstep(0.0, 0.08, vDato.y), smoothstep(0.22, 0.62, vDato.y) * 0.62, uFalda) * smoothstep(1.0, 0.86, vDato.y);
  vec3 laton = mix(oro * oro, dot(oro, vec3(0.42)) * vec3(0.98, 0.72, 0.4), 0.72);
  gl_FragColor = vec4(laton * (brillo + vDato.z * 1.6) * puntas * uVer, 1.0);
}`;

/** Cuerdas de latón en 3D: arpa en la portada, túnel entre secciones, línea quieta al final. */
export class Cuerdas {
  readonly malla: Mesh;
  private readonly u;
  private readonly pulsos = new Float32Array(N);
  private readonly pesos = [1, 0, 0, 0, 0];

  constructor(oro: Texture) {
    const puntos = new Float32Array(N * (TRAMOS + 1) * 2 * 3);
    const caras: number[] = [];
    let k = 0;
    for (let c = 0; c < N; c++) {
      for (let s = 0; s <= TRAMOS; s++) {
        for (const lado of [-1, 1]) puntos.set([c / (N - 1), s / TRAMOS, lado], 3 * k++);
        if (s < TRAMOS) {
          const a = k - 2;
          caras.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
        }
      }
    }
    const geometria = new BufferGeometry();
    geometria.setAttribute("position3", new BufferAttribute(puntos, 3));
    geometria.setIndex(caras);
    this.u = {
      uT: { value: 0 }, uVol: { value: 1 }, uVer: { value: 0 }, uAspecto: { value: 1.7 },
      uPeso: { value: this.pesos }, uFalda: { value: 1 }, uPulso: { value: this.pulsos }, tOro: { value: oro },
    };
    this.malla = new Mesh(geometria, new ShaderMaterial({
      uniforms: this.u, vertexShader: vertice, fragmentShader: fragmento,
      blending: AdditiveBlending, side: DoubleSide, transparent: true, depthTest: false, depthWrite: false,
    }));
    this.malla.frustumCulled = false;
  }

  cuadro(dt: number, tiempo: number, vol: number, aspecto: number, forma: Forma | "nada", ver: number): void {
    this.u.uT.value = tiempo;
    this.u.uVol.value = vol;
    this.u.uAspecto.value = aspecto;
    this.u.uVer.value = damp(this.u.uVer.value, ver, 6, dt);
    const oculta = this.u.uVer.value < 0.01;
    this.malla.visible = !oculta;
    if (forma !== "nada") FORMAS.forEach((nombre, n) => {
      const meta = nombre === forma ? 1 : 0;
      this.pesos[n] = oculta ? meta : damp(this.pesos[n]!, meta, 3.2, dt);
    });
    this.u.uFalda.value = this.pesos[0]!;
    for (let n = 0; n < N; n++) this.pulsos[n]! *= Math.exp(-2.6 * dt);
  }

  /** Toca las cuerdas del arpa que el puntero cruzó entre dos posiciones de pantalla (-1 a 1). */
  tocar(antes: number, ahora: number, y: number, camara: PerspectiveCamera): number[] {
    if (this.pesos[0]! < 0.7) return [];
    const ancho = Math.min(this.u.uAspecto.value, 1.9) * 0.72;
    const tocadas: number[] = [];
    const [abajo, arriba] = [new Vector3(), new Vector3()];
    for (let n = 0; n < N; n++) {
      const id = n / (N - 1);
      abajo.set((-1.3 + 5.9 * id) * ancho, -4.2, 2.6 - 4.2 * id).project(camara);
      arriba.set((-3.4 + 6.5 * id) * ancho, 4.4, -0.4 - 2.8 * id).project(camara);
      const x = abajo.x + ((arriba.x - abajo.x) * (-y - abajo.y)) / (arriba.y - abajo.y);
      if ((x - antes) * (x - ahora) <= 0 && antes !== ahora) {
        this.pulsos[n] = Math.min(1, this.pulsos[n]! + 0.35 + Math.abs(ahora - antes) * 4);
        tocadas.push(id);
      }
    }
    return tocadas;
  }

  golpe(): void {
    this.pulsos.fill(1);
  }
}
