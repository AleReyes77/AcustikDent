# Arquitectura

```
Navegador ── Nginx ──┬── /static/ y /media/ (archivos)
                     └── Gunicorn + Django ──┬── PostgreSQL  citas, contenido, cuentas
                                             ├── Redis       caché, sesiones, límites
                                             └── Stripe      anticipo (opcional)
```

## Carpetas

| Carpeta | Qué hay |
| --- | --- |
| `apps/clinica` | Contenido: tratamientos, especialistas, materiales, galería, opiniones |
| `apps/citas` | Agenda, precios, reservas, pagos, correos y panel de citas |
| `apps/cuentas` | Personas, registro y entrada |
| `config` | Ajustes por entorno y `reglas.py`, con los números del negocio |
| `frontend/src/gl` | El lienzo: telón, cuerdas y piezas |
| `frontend/src/ui` | Formulario, mapa, fader, letras, sonido |
| `templates` | HTML completo desde el servidor |

## Decisiones

**No se da dos veces la misma hora.** Cada cita ocupa casillas de 15 minutos y la base de datos impide repetir especialista y casilla. Si dos personas confirman a la vez, una guarda y la otra recibe «elige otra». No depende de que el código revise antes.

**El precio lo pone el servidor.** El formulario manda qué, con quién y cuándo. La cita guarda su precio: cambiar la tarifa no altera las ya dadas.

**Reintentar no duplica.** El formulario lleva un identificador de envío y los avisos de Stripe se anotan una sola vez.

**El enlace es la llave.** Quien reserva sin cuenta entra a su cita con una dirección imposible de adivinar. Esas páginas no se indexan ni se filtran a otros sitios. Una cita hecha sin cuenta no aparece sola en la cuenta que use el mismo correo.

**Primero el HTML.** Todo se lee y se reserva sin JavaScript. El lienzo es decoración encima de contenido real, y con «reducir movimiento» no se carga.

**Un solo lienzo.** Las transiciones mezclan dos fotos o videos con una máscara en la tarjeta gráfica. Con WebGL, y no con `canvas` 2D ni CSS, se deforman imágenes a pantalla completa sin ocupar el procesador.

## Rendimiento

- El lienzo pinta como máximo 1,6 millones de puntos y baja su nitidez si el equipo no llega a 50 cuadros por segundo. La recupera cuando puede.
- El grosor de las letras avanza de 30 en 30: el navegador reutiliza cada versión de la fuente. Ese cambio bajó el cálculo de disposición del 31 % al 8 % del tiempo.
- Solo se guardan en memoria las fotos y los videos cercanos, y solo corren los videos visibles.
- La portada cacheada se olvida en cuanto algo cambia en el panel.

## Seguridad

- Política de contenido estricta: sin estilos ni guiones en línea, salvo los firmados con un código de un solo uso.
- Límites de intentos en entrada, registro, búsqueda, reserva y cupones, por visitante.
- Contraseñas con las reglas de Django, cookies seguras y HSTS.
- Lo subido se vuelve a codificar; Nginx nunca lo ejecuta.
- El archivo de exportación neutraliza fórmulas de Excel.
- Contenedores sin privilegios y con disco de solo lectura.
