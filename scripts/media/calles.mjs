/**
 * Trae de OpenStreetMap las calles alrededor de la clínica y las guarda como líneas en metros.
 * Uso: node scripts/media/calles.mjs. Los datos son de sus colaboradores, con licencia ODbL.
 */
import { writeFileSync } from "node:fs";

const [LAT, LON, RADIO] = [12.1235, -86.2625, 1500];
const CLASES = { primary: 3, secondary: 3, trunk: 3, tertiary: 2, residential: 1, unclassified: 1, living_street: 1, primary_link: 2, secondary_link: 2, trunk_link: 2, tertiary_link: 1, service: 0, footway: 0 };
const consulta = `[out:json][timeout:40];(way["highway"~"^(${Object.keys(CLASES).join("|")})$"](around:${RADIO},${LAT},${LON});way["leisure"="park"](around:${RADIO},${LAT},${LON}););out geom;`;
const respuesta = await fetch("https://overpass-api.de/api/interpreter", {
  method: "POST",
  headers: { "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "mapa-estatico/1.0" },
  body: new URLSearchParams({ data: consulta }),
});
if (!respuesta.ok) throw new Error(`Overpass respondió ${respuesta.status}`);
const { elements } = await respuesta.json();

const metros = ({ lat, lon }) => [
  Math.round((lon - LON) * 111320 * Math.cos((LAT * Math.PI) / 180)),
  Math.round((LAT - lat) * 110574),
];
const calles = [], parques = [], nombres = new Map();
for (const { geometry, tags } of elements) {
  const puntos = geometry.map(metros);
  if (tags.leisure === "park") { parques.push(puntos.flat()); continue; }
  const clase = CLASES[tags.highway];
  calles.push([clase, ...puntos.flat()]);
  if (tags.name && clase >= 2) {
    const largo = Math.hypot(puntos.at(-1)[0] - puntos[0][0], puntos.at(-1)[1] - puntos[0][1]);
    const centro = puntos[Math.floor(puntos.length / 2)];
    if (largo > (nombres.get(tags.name)?.largo ?? 120)) nombres.set(tags.name, { largo, centro });
  }
}
const rotulos = [...nombres].map(([nombre, { centro }]) => [nombre, ...centro]);
writeFileSync("static/mapa/calles.json", JSON.stringify({ calles, parques, rotulos }));
console.log(calles.length, "calles,", parques.length, "parques,", rotulos.length, "nombres");
