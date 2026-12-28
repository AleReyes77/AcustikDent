/** Cuentas del calendario, separadas de la página para poder probarlas. */

const dos = (n: number): string => String(n).padStart(2, "0");
export const claveMes = (anio: number, mes: number): string => `${anio}-${dos(mes + 1)}`;

/** Los días de un mes con los huecos de la primera semana, que empieza en lunes. */
export function semanas(anio: number, mes: number): (string | null)[] {
  const huecos = (new Date(Date.UTC(anio, mes, 1)).getUTCDay() + 6) % 7;
  const dias = new Date(Date.UTC(anio, mes + 1, 0)).getUTCDate();
  return [...Array<null>(huecos).fill(null), ...Array.from({ length: dias }, (_, n) => `${claveMes(anio, mes)}-${dos(n + 1)}`)];
}

/** Cuántas horas libres, en cuatro pesos de letra: ninguna, pocas, varias y muchas. */
export const peso = (libres: number): 0 | 1 | 2 | 3 => (libres <= 0 ? 0 : libres < 5 ? 1 : libres < 13 ? 2 : 3);

export interface Precio {
  base: number;
  temporada: string;
  ajuste: number;
  cupon: string;
  descuento: number;
  total: number;
}

const monto = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", trailingZeroDisplay: "stripIfInteger" } as Intl.NumberFormatOptions);
export const dinero = (cantidad: number): string => monto.format(cantidad);

/** Los renglones del precio: el total siempre, lo demás solo si cambia algo. */
export function renglones(precio: Precio): [string, string][] {
  const lista: [string, string][] = [];
  if (precio.ajuste) lista.push([precio.temporada || "Temporada", dinero(precio.ajuste)]);
  if (precio.descuento) lista.push([`Cupón ${precio.cupon}`, dinero(-precio.descuento)]);
  if (lista.length) lista.unshift(["Precio", dinero(precio.base)]);
  return [...lista, ["Total", dinero(precio.total)]];
}

/** Metros en línea recta a una frase que sirve para salir de casa. Las calles alargan un tercio. */
export function distancia(metros: number): string {
  const camino = metros * 1.35;
  if (camino < 120) return "Estás en la puerta.";
  const largo = camino < 950 ? `${Math.round(camino / 50) * 50} metros` : `${(camino / 1000).toFixed(1)} km`;
  const aPie = Math.max(1, Math.round(camino / 78));
  const enCarro = Math.max(2, Math.round(camino / 330) + 1);
  return aPie <= 15 ? `Quedas a ${largo}: ${aPie} minutos a pie.` : `Quedas a ${largo}: ${enCarro} minutos en carro o ${aPie} a pie.`;
}
