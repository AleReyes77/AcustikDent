# AcustikDent

**La clínica dental que baja el volumen.** Sitio, agenda y panel de una clínica dental en Managua. El dentista suena a taladro; aquí todo empieza fuerte y se va callando: las letras adelgazan, las fotos se asientan, los decibeles bajan. Pero nada se queda quieto.

![La portada: una dentista atiende a un paciente que sonríe con la boca abierta, detrás de cuerdas doradas que vibran, y el título «El dentista, sin el ruido.»](docs/portada.webp)

> La clínica es inventada: el equipo, las opiniones, los precios y el teléfono son de muestra, y el sitio lo dice. Las fotos y los videos son reales, de autores acreditados en `/creditos/`.

## Verlo

| Quiero | Hago |
| --- | --- |
| El sitio completo | `npm start`, o **F5** en VS Code. Abre `http://localhost:5590` |
| Una copia sin servidor | `npm run vista` y después **Go Live**. Abre `http://127.0.0.1:5595` |
| Entrar al panel | `~/.venvs/acustikdent/bin/python manage.py createsuperuser` (en Windows, dentro de WSL) y luego `/admin/` |
| Producción | Copia `.env.example` como `.env`, complétalo y ejecuta `docker compose up --build` |

`npm start` prepara lo que falte: dependencias, interfaz, base de datos y contenido. Necesita Node 24 y Python 3.14. En Windows, Python corre dentro de WSL.

## Qué trae

**Para el paciente**
- Diez escenas que se transforman una en otra dentro de un solo lienzo WebGL. Las máscaras de cada corte son fotos reales: una gota, listones de madera, arena, pan de oro, espuma, seda.
- Citas con horas libres de verdad, por especialista y por día. Se cambian o cancelan desde un enlace privado, sin crear cuenta.
- Cuenta opcional, correos de confirmación y archivo para el calendario.
- Un mapa del barrio que dice a cuánto queda, y sonido solo si se enciende.

**Para la clínica**
- Agenda del día por especialista y altas por teléfono con las mismas reglas que la web.
- Tratamientos, precios, temporadas, cupones, cierres, horarios, fotos y videos. Lo que se sube queda en WebP y sin ubicación.
- Dos grupos listos: Recepción lleva las citas; Dirección, además, precios y contenido.
- Anticipo con Stripe, si se configura. Los datos de la tarjeta nunca pasan por este servidor.

## Con qué está hecho

| Parte | Herramientas |
| --- | --- |
| Interfaz | TypeScript, Three.js, GLSL, GSAP con ScrollTrigger, Lenis, Vite |
| Servidor | Python 3.14, Django 6.1, Gunicorn |
| Datos | PostgreSQL y Redis en producción, SQLite en desarrollo |
| Despliegue | Docker Compose, Nginx, GitHub Actions |

Cómo encajan las piezas: [docs/arquitectura.md](docs/arquitectura.md). Por qué se ve así: [docs/diseno.md](docs/diseno.md).

## Comprobarlo

```bash
npm run typecheck && npm test && npm run build
pip install -r requirements-dev.txt
ruff check . && mypy . && pytest -n auto
```

Las pruebas cubren reservas simultáneas, precios, permisos, pagos, límites de intentos y la política de seguridad de cada página. La CI las repite con SQLite y con PostgreSQL, y levanta todo el conjunto de Docker.

## Antes de usarlo con una clínica de verdad

- Cambia el contenido desde el panel y pon `ACUSTIKDENT_DEMO=False` para quitar los avisos de muestra.
- Pide a un abogado que revise `/privacidad/`: es un punto de partida, no asesoría legal.
- Confirma con el equipo clínico cada texto sobre tratamientos y materiales.
- Pon HTTPS delante de Nginx, `ESQUEMA=https` y copias de seguridad de PostgreSQL.

## Licencia

Todos los derechos reservados. El código se publica como muestra de trabajo y no concede permiso de uso: ver [LICENSE](LICENSE). Las fotos, los videos y las fuentes conservan la licencia de sus autores: ver [docs/creditos.md](docs/creditos.md).
