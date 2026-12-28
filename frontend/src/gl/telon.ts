import { BufferAttribute, BufferGeometry, Mesh, ShaderMaterial, Texture, Vector2, Vector3, Vector4 } from "three";

/**
 * Cómo se pasa de una foto a otra. Cada corte usa el relieve de una foto real: ondas en el agua,
 * listones, arena, pan de oro, espuma acústica, seda y costillas de latón.
 *
 * forma: dirección del barrido (x, y), cuánto es radial y cuánto manda el relieve.
 * tela: suavidad del borde, ancho de la franja de oro y cuánto empuja la imagen.
 */
export const CORTES = {
  gota: { forma: [0, 0, 1, 0.16], tela: [0.07, 0.11, 0.13], oro: 0.45 },
  listones: { forma: [1, 0, 0, 0.5], tela: [0.09, 0.12, 0.07], oro: 0.6 },
  arena: { forma: [0.8, -0.6, 0, 0.5], tela: [0.12, 0.12, 0.07], oro: 0.8 },
  "pan-de-oro": { forma: [0.6, 0.35, 0, 0.68], tela: [0.1, 0.36, 0.05], oro: 1 },
  espuma: { forma: [0, -1, 0, 0.55], tela: [0.1, 0.1, 0.1], oro: 0.4 },
  seda: { forma: [-1, 0.25, 0, 0.42], tela: [0.17, 0.09, 0.17], oro: 0.35 },
  costillas: { forma: [0.45, -0.8, 0, 0.5], tela: [0.1, 0.14, 0.08], oro: 0.85 },
} as const satisfies Record<string, { forma: number[]; tela: number[]; oro: number }>;
export type Corte = keyof typeof CORTES;
export const ORDEN = Object.keys(CORTES) as Corte[];

const vertice = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = vec2(position.x * 0.5 + 0.5, 0.5 - position.y * 0.5);
  gl_Position = vec4(position.xy, 1.0, 1.0);
}`;

const fragmento = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tA, tA2, tB, tB2, tM, tOro, tEncima;
uniform vec4 eA, eB, eEncima, sA, sB, uForma;
uniform vec3 uTela, uAjusteA, uAjusteB;
uniform float mA, mB, uP, uT, uVol, uAspecto, uEncima, uOro;
uniform vec2 uRaton;

/* Una toma: la cámara nunca se queda quieta, y lo claro (el sujeto) se adelanta a lo oscuro.
   ajuste: acercamiento, profundidad y fase. */
vec3 toma(sampler2D t, sampler2D t2, float mezcla, vec4 e, vec3 ajuste, vec2 uv) {
  vec2 deriva = vec2(sin(uT * 0.21 + ajuste.z), cos(uT * 0.17 + ajuste.z * 1.7));
  vec2 q = (uv - 0.5) / (ajuste.x * (1.075 + 0.03 * sin(uT * 0.13 + ajuste.z))) + 0.5 + deriva * 0.011;
  float cuerda = sin(q.y * 46.0 + uT * 34.0) * sin(q.y * 9.0 - uT * 6.0);
  q.x += cuerda * 0.0042 * uVol;
  vec2 g = q * e.xy + e.zw;
  if (ajuste.y > 0.0) {
    float alto = dot(textureLod(t, g, 6.0).rgb, vec3(0.333));
    g += (deriva * 0.55 - uRaton * 0.8) * (alto - 0.22) * ajuste.y * e.xy;
  }
  vec3 c = texture2D(t, g).rgb;
  if (mezcla > 0.0) {
    float m = textureLod(tM, uv, 2.0).r;
    float k = smoothstep(m - 0.22, m + 0.22, mezcla * 1.5 - 0.25);
    c = mix(c, texture2D(t2, g + vec2(0.035 * (1.0 - k), 0.0) * e.xy).rgb, k);
  }
  return c;
}

/* s: izquierda, derecha, abajo y parejo. Con el último negativo, en vez de oscurecer aclara. */
vec3 sombrea(vec3 c, vec4 s, vec2 uv) {
  float k = s.x * smoothstep(0.78, 0.0, uv.x) + s.y * smoothstep(0.22, 1.0, uv.x) + s.z * smoothstep(0.42, 1.0, uv.y);
  if (s.w < 0.0) return mix(c, vec3(0.925, 0.91, 0.87), min(k - s.w, 0.94));
  return mix(c, vec3(0.078, 0.071, 0.055), clamp(k + s.w + 0.16 * smoothstep(0.35, 0.95, length(uv - 0.5)), 0.0, 0.94));
}

void main() {
  vec2 uv = vUv;
  vec3 c;
  if (uP <= 0.0) {
    c = sombrea(toma(tA, tA2, mA, eA, uAjusteA, uv), sA, uv);
  } else {
    float arco = sin(3.14159 * uP);
    float m = texture2D(tM, (uv - 0.5) / (1.0 + 0.3 * uP) + 0.5).r;
    vec2 desde = uv - vec2(0.5, 0.52);
    float radial = length(desde * vec2(uAspecto, 1.0)) / (0.56 * length(vec2(uAspecto, 1.0)));
    float campo = mix(mix(dot(uv - 0.5, uForma.xy) + 0.5, radial, uForma.z), m, uForma.w);
    float s = uTela.x;
    float e = uP * (1.0 + 2.0 * s + uTela.y) - s - uTela.y * 0.5;
    float queda = smoothstep(e - s, e + s, campo);
    float cerca = 1.0 - smoothstep(0.0, uTela.y, abs(campo - e));
    vec2 empuje = ((m - 0.5) * vec2(0.8, 0.6) + normalize(desde + 1e-4) * cerca * 0.7) * uTela.z * arco;
    vec3 a = vec3(0.0), b = vec3(0.0);
    if (queda > 0.0) a = sombrea(toma(tA, tA2, mA, eA, uAjusteA * vec3(1.0 + 0.3 * uP, 1.0, 1.0), uv + empuje), sA, uv);
    if (queda < 1.0) b = sombrea(toma(tB, tB2, mB, eB, uAjusteB * vec3(1.3 - 0.3 * uP, 1.0, 1.0), uv - empuje), sB, uv);
    c = mix(b, a, queda);
    vec3 oro = texture2D(tOro, uv * vec2(1.0, 0.66) + empuje * 2.0).rgb;
    float hoja = cerca * smoothstep(0.0, 0.55, m * 0.7 + cerca * 0.5) * uOro * smoothstep(0.0, 0.35, arco);
    c = mix(c, oro * (0.5 + 0.8 * m), hoja);
    c += oro * pow(cerca, 7.0) * 0.45 * arco * uOro;
  }
  if (uEncima > 0.0) {
    vec3 agua = texture2D(tEncima, uv * eEncima.xy + eEncima.zw).rgb;
    agua = max(agua - 0.16, 0.0) * 1.19;
    c += agua * uEncima * smoothstep(0.05, 0.7, uv.x);
  }
  // Grano fino: evita que los fondos oscuros se vean a franjas.
  float grano = fract(sin(dot(gl_FragCoord.xy + fract(uT) * 61.0, vec2(12.9898, 78.233))) * 43758.5453);
  gl_FragColor = vec4(c + (grano - 0.5) * 0.022, 1.0);
}`;

export function crearTelon(): { malla: Mesh; u: ReturnType<typeof uniformes> } {
  const u = uniformes();
  const geometria = new BufferGeometry();
  geometria.setAttribute("position", new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const malla = new Mesh(geometria, new ShaderMaterial({ uniforms: u, vertexShader: vertice, fragmentShader: fragmento, depthTest: false, depthWrite: false }));
  malla.frustumCulled = false;
  malla.renderOrder = -10;
  return { malla, u };
}

function uniformes() {
  const vacia = new Texture();
  return {
    tA: { value: vacia as Texture }, tA2: { value: vacia as Texture }, tB: { value: vacia as Texture }, tB2: { value: vacia as Texture },
    tM: { value: vacia as Texture }, tOro: { value: vacia as Texture }, tEncima: { value: vacia as Texture },
    eA: { value: new Vector4(1, 1, 0, 0) }, eB: { value: new Vector4(1, 1, 0, 0) }, eEncima: { value: new Vector4(1, 1, 0, 0) },
    sA: { value: new Vector4() }, sB: { value: new Vector4() }, uForma: { value: new Vector4() }, uTela: { value: new Vector3() },
    uAjusteA: { value: new Vector3(1, 0, 0) }, uAjusteB: { value: new Vector3(1, 0, 0) },
    mA: { value: 0 }, mB: { value: 0 }, uP: { value: 0 }, uT: { value: 0 }, uVol: { value: 0 }, uAspecto: { value: 1 },
    uEncima: { value: 0 }, uOro: { value: 0 }, uRaton: { value: new Vector2() },
  };
}

/** Recorta la foto como `object-fit: cover`, respetando su foco. */
export function encuadre(destino: Vector4, ancho: number, alto: number, aspecto: number, foco: readonly [number, number]): void {
  const propio = ancho / alto;
  const x = propio > aspecto ? aspecto / propio : 1;
  const y = propio > aspecto ? 1 : propio / aspecto;
  destino.set(x, y, (1 - x) * foco[0], (1 - y) * foco[1]);
}
