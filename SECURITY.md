# Política de seguridad

## Reportar un fallo

No abras un *issue* público: así el fallo quedaría a la vista antes de arreglarse. Usa el canal privado de GitHub:
[Reportar en privado](https://github.com/AleReyes77/AcustikDent/security/advisories/new).

Cuenta qué versión probaste, los pasos para repetirlo y qué podría lograr un atacante. Recibirás una primera respuesta en
un plazo de 7 días. Prueba solo en tu propia copia, nunca contra el sitio publicado ni con datos de otras personas.

## Cómo se protege el sistema

- CSP estricta: sin estilos ni guiones en línea, salvo los firmados con un código de un solo uso. Trusted Types impide convertir texto en HTML.
- Sin cámara, micrófono, ubicación ni pagos para el navegador; ninguna otra web puede mostrar el sitio en un marco ni incrustar sus fotos.
- Protección CSRF, límites de intentos y contraseñas con las reglas de Django.
- Contenedores sin administrador ni permisos extra; el del sitio, de solo lectura.

## Cómo se protege el repositorio

- A `main` solo se llega con un *pull request* y commits firmados, después de pasar las pruebas. No se puede reescribir ni borrar.
- CodeQL analiza el código, Dependabot vigila las bibliotecas y GitHub rechaza los envíos que contengan claves.
- Cada versión de `main` queda firmada por GitHub junto con la lista de sus bibliotecas (SBOM). Para comprobar que una copia
  es la original, descarga `codigo-….tar` de la ejecución de «Cadena de suministro» y usa:
  `gh attestation verify codigo-….tar --repo AleReyes77/AcustikDent`
