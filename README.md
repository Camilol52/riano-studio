# Riaño Studio

App de escritorio que convierte videos sin cortar en reels listos para publicar. Elige las mejores tomas, propone la
edición, la arma y deja pedir cambios por chat. La IA corre en el equipo del usuario, sin nube y sin costo por video.

> **Este repositorio es un extracto del motor de un producto comercial.** Están las piezas donde se toman las
> decisiones, con sus pruebas. No trae la app, el instalador ni el render, así que no sirve para editar videos.
> El código completo se muestra en entrevista.

**[Ver la app funcionando](https://ing-camilo.vercel.app/es#studio)** (recorrido en video de dos minutos y medio)

![De los videos sin cortar al video listo](docs/flujo.svg)

| Estilos de texto | Modo cinematográfico |
| --- | --- |
| ![Catálogo de estilos de la app](docs/estilos.jpg) | ![Opciones del modo cinematográfico](docs/cinematografico.jpg) |

## La idea

Un modelo de 7B cabe en una tarjeta gráfica normal, pero solo no edita bien: cita frases que nadie dijo, pone cosas
encima de la cara y, si le pides otro color, de paso cambia el título. La app funciona porque el modelo decide poco y
todo lo que decide se revisa.

1. **La IA solo llena un formulario.** Escribe un JSON con forma fija. No dibuja ni genera código.
2. **Cada cosa se ancla a lo que se dice.** Si el plan pone un emoji en una frase que no existe, se quita. Si la frase
   existe pero el segundo está mal, se corrige.
3. **El chat no toca lo que no se nombró.** La respuesta sale de comparar los dos planes, no de lo que el modelo dice
   que hizo.
4. **Nada se entrega sin auditoría.** Cada error que apareció en un video terminó como una revisión automática.

## Qué hay aquí

| Archivo | Qué resuelve |
| --- | --- |
| [`motor/tomas.py`](motor/tomas.py) | Cuál de las veces que se dijo una línea es la buena, y qué voz es de alguien detrás de la cámara |
| [`motor/guion.py`](motor/guion.py) | Si hay guion, qué frases pertenecen a él y cuáles son charla de rodaje |
| [`motor/vocabulario.py`](motor/vocabulario.py) | Marcas mal escritas y tildes que Whisper omite |
| [`motor/plan.py`](motor/plan.py) | La forma del plan y las reglas que lo corrigen |
| [`motor/director.py`](motor/director.py) | Pedir el plan al modelo, ajustarlo por chat y proteger lo demás |
| [`motor/auditoria.py`](motor/auditoria.py) | Diez revisiones antes del render: rostro libre, zona visible de Instagram, textos repetidos y más |
| [`pruebas/`](pruebas) | Un caso por cada regla. No necesitan GPU, modelo ni videos |

## Probarlo

Con Python 3.11 o superior:

```
pip install -e .[dev]
pytest
python -m ejemplos.plan_corregido
```

El ejemplo toma un plan con errores típicos del modelo y muestra qué se corrigió:

```
color «verde» no válido
quité el título «Otra vez por anuncio?»: se cruza con el gancho
quité el emoji rocket en «despega tu negocio»: no se dice en el video
```

## Decisiones que vale la pena mirar

**La mejor toma no es la última.** La primera versión se quedaba con la última y a veces
era un intento a medias. Ahora cada toma tiene un puntaje: qué tan completa está, si la persona habla a cámara, qué tan
segura fue la transcripción y qué tan firme suena la voz. La última solo gana en un empate.

**Empezar igual no es decir lo mismo.** «Si eres una persona desorganizada» y «Si eres una persona pesimista» comparten
casi todas las palabras y son dos ideas. Comparar el texto completo las juntaba. Ahora se comparan solo las palabras con
contenido.

**Con guion no se usa IA.** Alinear lo dicho con lo escrito es comparar palabras. Siempre da lo mismo, tarda
milisegundos y se puede probar.

**Un tope de salida.** Sin límite de tokens, con un video de 2,5 minutos el modelo se quedó más de 5 minutos repitiendo
la misma lista.

## Límites

- Está pensado para español y para una persona hablando a cámara.
- Las listas de charla de rodaje y los umbrales salieron de videos reales, pero de pocas personas. Con otro acento u
  otra forma de grabar habrá que ajustarlos.
- La auditoría mide lo que se puede medir. Que un video atrape o no lo decide alguien mirándolo.

## Cómo se hizo

El producto, las reglas de edición y las decisiones son mías, y salen de mi trabajo como editor de video. El código lo
escribí con Claude Code bajo mi dirección. Para este repositorio las piezas se simplificaron y se separaron del resto de
la app.

Camilo Riaño · [ing-camilo.vercel.app](https://ing-camilo.vercel.app) · [Licencia](LICENSE): todos los derechos reservados
