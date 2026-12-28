import assert from "node:assert/strict";
import { test } from "node:test";
import { claveMes, dinero, distancia, peso, renglones, semanas } from "../src/lib/agenda.ts";

const precio = { base: 480, temporada: "", ajuste: 0, cupon: "", descuento: 0, total: 480 };

test("la clave del mes lleva dos cifras", () => {
  assert.equal(claveMes(2026, 0), "2026-01");
  assert.equal(claveMes(2026, 11), "2026-12");
});

test("la semana empieza en lunes", () => {
  const marzo = semanas(2026, 2); // el 1 de marzo de 2026 es domingo
  assert.equal(marzo.indexOf("2026-03-01"), 6);
  assert.equal(marzo.at(-1), "2026-03-31");
  assert.equal(semanas(2027, 1)[0], "2027-02-01"); // cae en lunes: sin huecos
});

test("febrero de un año bisiesto tiene 29 días", () => {
  assert.equal(semanas(2028, 1).filter(Boolean).length, 29);
});

test("más horas libres, más peso", () => {
  assert.deepEqual([0, 1, 4, 5, 12, 13, 40].map(peso), [0, 1, 1, 2, 2, 3, 3]);
});

test("el dinero solo lleva centavos si los hay", () => {
  assert.equal(dinero(1350), "$1,350");
  assert.equal(dinero(80.5), "$80.50");
  assert.equal(dinero(-15), "-$15");
});

test("sin descuentos hay un solo renglón", () => {
  assert.deepEqual(renglones(precio), [["Total", "$480"]]);
});

test("con temporada y cupón se ve toda la cuenta", () => {
  const todo = { ...precio, temporada: "Semanas tranquilas", ajuste: -48, cupon: "CALMA", descuento: 43.2, total: 388.8 };
  assert.deepEqual(renglones(todo), [
    ["Precio", "$480"],
    ["Semanas tranquilas", "-$48"],
    ["Cupón CALMA", "-$43.20"],
    ["Total", "$388.80"],
  ]);
});

test("la distancia se dice como la diría una persona", () => {
  assert.equal(distancia(20), "Estás en la puerta.");
  assert.match(distancia(400), /550 metros: 7 minutos a pie/);
  assert.match(distancia(4000), /5\.4 km: \d+ minutos en carro/);
});
