"""Contenido inicial del sitio. Después se edita desde el panel."""

from typing import Any

TRATAMIENTOS: list[dict[str, Any]] = [
    {
        "slug": "limpieza",
        "nombre": "Limpieza profunda",
        "frase": "Ultrasonido suave y agua tibia, sin raspar.",
        "descripcion": "Quitamos sarro y manchas con ultrasonido de baja vibración y polvo fino "
        "de glicina. El agua sale tibia, para que los dientes sensibles no salten.",
        "pasos": "Revisamos encías y te mostramos en pantalla dónde se acumula el sarro.\n"
        "Lo soltamos con ultrasonido y agua tibia.\n"
        "Pulimos y te damos una rutina de dos minutos para la casa.",
        "duracion": 60,
        "precio": 65,
    },
    {
        "slug": "blanqueamiento",
        "nombre": "Blanqueamiento",
        "frase": "Hasta el tono que te queda bien, no el más blanco.",
        "descripcion": "Gel de peróxido en tres rondas cortas, con las encías protegidas. Elegimos "
        "el tono junto al color de tus ojos y tu piel, y paramos cuando se ve natural.",
        "pasos": "Tomamos una foto del tono de hoy.\n"
        "Protegemos encías y labios.\n"
        "Aplicamos el gel tres veces, quince minutos cada una.\n"
        "Comparamos con la foto y decides si seguimos.",
        "duracion": 90,
        "precio": 240,
    },
    {
        "slug": "carillas",
        "nombre": "Carillas de porcelana",
        "frase": "Láminas de medio milímetro, pulidas a mano.",
        "descripcion": "Las diseñamos sobre tu foto, las pruebas en resina y solo entonces se "
        "hacen en porcelana. Gastamos lo mínimo del diente, y a veces nada.",
        "pasos": "Dibujamos la forma sobre tu sonrisa, contigo delante de la pantalla.\n"
        "Te llevas puesta una prueba en resina.\n"
        "El laboratorio hace las definitivas en diez días.\n"
        "Las pegamos una por una.",
        "duracion": 120,
        "precio": 420,
        "precio_nota": "por pieza",
    },
    {
        "slug": "implante",
        "nombre": "Implante con corona",
        "frase": "Una raíz de titanio y un diente que no se nota.",
        "descripcion": "Planeamos la posición en 3D y colocamos el implante con guía, por una "
        "abertura pequeña. El precio incluye el implante, el pilar y la corona.",
        "pasos": "Hacemos una tomografía y planeamos la posición.\n"
        "Colocamos el implante con anestesia y, si quieres, con sedación.\n"
        "Esperamos a que el hueso lo abrace: de dos a cuatro meses.\n"
        "Ponemos la corona definitiva.",
        "duracion": 90,
        "precio": 1350,
    },
    {
        "slug": "corona",
        "nombre": "Corona de zirconio",
        "frase": "Para el diente que ya no aguanta otro empaste.",
        "descripcion": "Cubrimos el diente dañado con una pieza de zirconio tallada a partir de un "
        "escaneo. Sin pasta en la boca y sin arcadas.",
        "pasos": "Escaneamos la boca con una cámara pequeña.\n"
        "Preparamos el diente y sales con una corona provisional.\n"
        "A la semana colocamos la definitiva.",
        "duracion": 90,
        "precio": 480,
    },
    {
        "slug": "alineadores",
        "nombre": "Alineadores invisibles",
        "frase": "Mueven los dientes sin brackets ni alambres.",
        "descripcion": "Una serie de férulas transparentes que cambias cada dos semanas. Antes de "
        "empezar ves en pantalla cómo va a quedar.",
        "pasos": "Escaneamos y simulamos el movimiento completo.\n"
        "Te entregamos las primeras férulas.\n"
        "Nos vemos cada seis semanas para revisar.",
        "duracion": 60,
        "precio": 2200,
        "precio_nota": "tratamiento completo",
    },
    {
        "slug": "endodoncia",
        "nombre": "Endodoncia",
        "frase": "Quita el dolor y salva el diente en una visita.",
        "descripcion": "Limpiamos el nervio dañado con microscopio y limas de motor silencioso. La "
        "mayoría termina en una sola cita.",
        "pasos": "Dormimos la zona y esperamos hasta que no sientas nada.\n"
        "Limpiamos y sellamos los conductos con microscopio.\n"
        "Te llamamos esa misma noche para saber cómo sigues.",
        "duracion": 90,
        "precio": 290,
    },
    {
        "slug": "resina",
        "nombre": "Resina estética",
        "frase": "Caries y golpes, reparados del color de tu diente.",
        "descripcion": "Quitamos solo lo dañado y reconstruimos por capas, imitando la "
        "transparencia del esmalte.",
        "pasos": "Dormimos la zona.\n"
        "Quitamos la caries.\n"
        "Reconstruimos por capas y pulimos hasta que la lengua no lo note.",
        "duracion": 60,
        "precio": 85,
    },
]

LUNES_A_VIERNES = range(5)
ESPECIALISTAS: list[dict[str, Any]] = [
    {
        "slug": "irene-solorzano",
        "nombre": "Dra. Irene Solórzano",
        "cargo": "Estética y carillas",
        "frase": "Si al final se nota que fuiste al dentista, algo hice de más.",
        "base": "esp-1",
        "atiende": ["carillas", "blanqueamiento", "resina", "corona"],
        "horario": [(d, "08:00", "12:00") for d in LUNES_A_VIERNES]
        + [(d, "13:30", "18:00") for d in LUNES_A_VIERNES],
    },
    {
        "slug": "julian-mairena",
        "nombre": "Dr. Julián Mairena",
        "cargo": "Implantes y cirugía",
        "frase": "Explico todo dos veces: antes de empezar y cuando me lo pidas.",
        "base": "esp-2",
        "atiende": ["implante", "corona"],
        "horario": [(d, "09:00", "17:00") for d in (0, 1, 3, 4)],
    },
    {
        "slug": "clara-benavides",
        "nombre": "Dra. Clara Benavides",
        "cargo": "Ortodoncia y prevención",
        "frase": "Los primeros quince minutos no toco nada. Solo escucho.",
        "base": "esp-3",
        "atiende": ["alineadores", "limpieza", "blanqueamiento"],
        "horario": [(d, "08:00", "16:00") for d in LUNES_A_VIERNES] + [(5, "08:30", "13:00")],
    },
    {
        "slug": "tomas-arguello",
        "nombre": "Dr. Tomás Argüello",
        "cargo": "Endodoncia",
        "frase": "Trabajo con microscopio y sin prisa. Una cosa ayuda a la otra.",
        "base": "esp-4",
        "atiende": ["endodoncia", "resina", "limpieza"],
        "horario": [(d, "10:00", "18:00") for d in (1, 2, 3, 4)] + [(5, "08:30", "13:00")],
    },
]

MATERIALES: list[dict[str, Any]] = [
    {
        "nombre": "Disilicato de litio",
        "uso": "Carillas y coronas de los dientes de adelante",
        "resistencia": "400 a 500 MPa",
        "aspecto": "Deja pasar la luz casi como el esmalte.",
        "base": "mat-disilicato",
    },
    {
        "nombre": "Zirconio",
        "uso": "Coronas de muelas y puentes",
        "resistencia": "900 a 1200 MPa",
        "aspecto": "Más opaco. Donde muerdes fuerte, la fuerza manda.",
        "base": "mat-zirconio",
    },
    {
        "nombre": "Porcelana feldespática",
        "uso": "Carillas muy finas, hechas a pincel",
        "resistencia": "60 a 100 MPa",
        "aspecto": "La más parecida a un diente. También la más delicada.",
        "base": "mat-feldespato",
    },
    {
        "nombre": "Resina nanohíbrida",
        "uso": "Caries, golpes y retoques en una sola visita",
        "resistencia": "100 a 160 MPa",
        "aspecto": "Se mezcla por capas hasta igualar tu tono.",
        "base": "mat-resina",
    },
    {
        "nombre": "Oro dental",
        "uso": "Incrustaciones en muelas, para quien las quiera",
        "resistencia": "Se desgasta como tu esmalte",
        "aspecto": "No se disimula. De eso se trata.",
        "base": "pan-de-oro",
    },
]

COMODIDADES: list[dict[str, Any]] = [
    {
        "nombre": "Una sala para dos",
        "texto": "Dos sillones, listones de madera que absorben el eco y ninguna televisión. "
        "Damos una cita por hora, así que no hay fila.",
        "base": "sala",
    },
    {
        "nombre": "Audífonos con cancelación",
        "texto": "Son tuyos durante toda la cita. Trae tu lista o elige la nuestra. "
        "También puedes elegir que no suene nada.",
        "base": "audifonos",
    },
    {
        "nombre": "Sedación consciente",
        "texto": "Respiras óxido nitroso por la nariz y el cuerpo se afloja. Sigues despierto y a "
        "los cinco minutos de quitarlo puedes manejar.",
        "base": "sedacion",
    },
    {
        "nombre": "Tu boca en pantalla",
        "texto": "Ves lo mismo que nosotros, en el momento. Si prefieres no mirar, la apagamos.",
        "base": "pantalla",
    },
    {
        "nombre": "Té antes de irte",
        "texto": "Tibio, no caliente, por la anestesia. Te quedas el rato que quieras.",
        "base": "te",
    },
]

GALERIA: list[dict[str, Any]] = [
    {"titulo": "La sala, a las ocho de la mañana", "base": "llegada"},
    {"titulo": "La bienvenida en la cabina uno", "base": "recibe", "video_base": "recibe"},
    {"titulo": "Quince minutos de charla antes de empezar", "base": "escucha"},
    {"titulo": "Piano en vivo los viernes", "base": "piano-foto", "video_base": "piano"},
    {"titulo": "Con espejo, para que veas cada paso", "base": "espejo", "video_base": "espejo"},
    {"titulo": "Porcelana recién pulida", "base": "mat-feldespato"},
    {"titulo": "Blanqueamiento con los lentes puestos", "base": "lampara"},
    {"titulo": "La cabina uno, antes de abrir", "base": "cabina"},
    {"titulo": "Cuatro manos y la guía en 3D", "base": "revision"},
    {"titulo": "Las costillas de latón de la entrada", "base": "costillas"},
    {"titulo": "Ultrasonido suave, sin prisa", "base": "trabajo"},
    {"titulo": "Pulido final en el taller", "base": "taller"},
    {"titulo": "Dos personas por paciente", "base": "equipo", "video_base": "equipo"},
    {"titulo": "Té para la salida", "base": "taza-foto", "video_base": "taza"},
]

OPINIONES: list[dict[str, Any]] = [
    {
        "autor": "Marcela R.",
        "texto": "Llevaba once años sin ir. Me pusieron los audífonos y me enteré de que habían "
        "terminado porque me tocaron el hombro.",
        "tratamiento": "endodoncia",
    },
    {
        "autor": "Óscar T.",
        "texto": "Levanté la mano tres veces y las tres pararon. Nadie suspiró.",
        "tratamiento": "implante",
    },
    {
        "autor": "Daniela M.",
        "texto": "Mi mamá no notó las carillas. Me dijo que me veía descansada.",
        "tratamiento": "carillas",
    },
    {
        "autor": "Rubén A.",
        "texto": "Entré a las nueve y me atendieron a las nueve. Pensé que me había equivocado de "
        "lugar.",
        "tratamiento": "limpieza",
    },
    {
        "autor": "Sofía L.",
        "texto": "Fui por una muela y me quedé media hora más tomando té.",
        "tratamiento": "corona",
    },
]
