/** Lo que comparten la escena, el sonido y el fader. */
export const estado = {
  /** De 1 (la calle) a 0 (la salida): baja con la página. */
  volumen: 1,
  /** Cuánto vibra todo ahora mismo. */
  fuerza: 1,
  /** Puntero, de -1 a 1 desde el centro. */
  x: 0,
  y: 0,
};

addEventListener("pointermove", (evento) => {
  estado.x = (evento.clientX / innerWidth) * 2 - 1;
  estado.y = (evento.clientY / innerHeight) * 2 - 1;
}, { passive: true });
