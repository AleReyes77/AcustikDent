import { $ } from "../lib/env.ts";
import { estado } from "../lib/estado.ts";

/**
 * Sonido opcional, apagado de entrada. Un acorde grave que se aclara o se apaga con el volumen de
 * la página, y una nota por cada cuerda que se toca. Todo se genera aquí: no se descarga nada.
 */
export function sonido(): (nota: number) => void {
  const boton = $("[data-sonido]");
  const texto = $("[data-sonido-estado]");
  if (!boton || !texto || !("AudioContext" in window)) return () => undefined;
  let audio: AudioContext | undefined;
  let salida: GainNode;
  let filtro: BiquadFilterNode;
  let prendido = false;
  let ultima = 0;

  const armar = (): void => {
    audio = new AudioContext();
    salida = new GainNode(audio, { gain: 0 });
    filtro = new BiquadFilterNode(audio, { type: "lowpass", frequency: 900, Q: 0.6 });
    filtro.connect(salida).connect(audio.destination);
    for (const [hz, nivel, desvio] of [[73.4, 0.3, 0], [110, 0.22, 4], [146.8, 0.16, -5], [220, 0.09, 6], [277.2, 0.06, -3]] as const) {
      const voz = new OscillatorNode(audio, { type: "triangle", frequency: hz, detune: desvio });
      const nota = new GainNode(audio, { gain: nivel });
      const vaiven = new OscillatorNode(audio, { frequency: 0.05 + hz / 3000 });
      const hondo = new GainNode(audio, { gain: nivel * 0.45 });
      vaiven.connect(hondo).connect(nota.gain);
      voz.connect(nota).connect(filtro);
      voz.start();
      vaiven.start();
    }
    setInterval(() => {
      if (!audio || !prendido) return;
      filtro.frequency.setTargetAtTime(170 + 1500 * estado.volumen ** 2, audio.currentTime, 0.5);
      salida.gain.setTargetAtTime(document.hidden ? 0 : 0.05 + 0.17 * estado.volumen, audio.currentTime, 0.6);
    }, 200);
  };

  boton.addEventListener("click", () => {
    if (!audio) armar();
    prendido = !prendido;
    void audio!.resume();
    if (!prendido) salida.gain.setTargetAtTime(0, audio!.currentTime, 0.15);
    boton.ariaPressed = String(prendido);
    texto.textContent = prendido ? "encendido" : "apagado";
  });

  /** Escala de re mayor sin notas que choquen: cualquier barrido suena bien. */
  const escala = [293.7, 329.6, 370, 440, 493.9, 587.3, 659.3, 740, 880, 987.8];
  return (lugar) => {
    if (!audio || !prendido || audio.currentTime - ultima < 0.045) return;
    ultima = audio.currentTime;
    const voz = new OscillatorNode(audio, { type: "triangle", frequency: escala[Math.floor(lugar * (escala.length - 0.01))]! });
    const nota = new GainNode(audio, { gain: 0 });
    nota.gain.setValueAtTime(0.0001, ultima);
    nota.gain.exponentialRampToValueAtTime(0.09, ultima + 0.008);
    nota.gain.exponentialRampToValueAtTime(0.0001, ultima + 1.6);
    voz.connect(nota).connect(audio.destination);
    voz.start(ultima);
    voz.stop(ultima + 1.7);
  };
}
