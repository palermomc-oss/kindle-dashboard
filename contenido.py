# -*- coding: utf-8 -*-
"""Contenido que rota cada día en la parte de abajo de la pantalla.

Se alterna: un día frase, otro día palabra en italiano, otro día dato curioso.
Puedes agregar, quitar o cambiar lo que quieras: solo respeta el formato.
"""

FRASES = [
    ("Caminante, no hay camino, se hace camino al andar.", "Antonio Machado"),
    ("El que lee mucho y anda mucho, ve mucho y sabe mucho.", "Miguel de Cervantes"),
    ("Toda la vida es sueño, y los sueños, sueños son.", "Calderón de la Barca"),
    ("Solo sé que no sé nada.", "Atribuida a Sócrates"),
    ("Ningún hombre se baña dos veces en el mismo río.", "Heráclito"),
    ("Nada en exceso.", "Templo de Delfos"),
    ("Conócete a ti mismo.", "Templo de Delfos"),
    ("Mens sana in corpore sano.", "Juvenal"),
    ("Carpe diem: aprovecha el día.", "Horacio"),
    ("Festina lente: apresúrate despacio.", "Augusto, según Suetonio"),
    ("La fortuna ayuda a los audaces.", "Virgilio"),
    ("Pienso, luego existo.", "René Descartes"),
    ("Hay que cultivar nuestro jardín.", "Voltaire"),
    ("Quien tiene un porqué para vivir soporta casi cualquier cómo.", "Friedrich Nietzsche"),
    ("No hay viento favorable para quien no sabe adónde va.", "Atribuida a Séneca"),
    ("Eppur si muove. (Y sin embargo, se mueve.)", "Atribuida a Galileo"),
    ("Nel mezzo del cammin di nostra vita…", "Dante Alighieri"),
    ("Chi va piano va sano e va lontano.", "Proverbio italiano"),
    ("Vísteme despacio, que tengo prisa.", "Dicho popular"),
    ("Al buen entendedor, pocas palabras bastan.", "Refrán"),
    ("Más vale maña que fuerza.", "Refrán"),
    ("El hábito no hace al monje.", "Refrán"),
    ("Dime con quién andas y te diré quién eres.", "Refrán"),
    ("Il dolce far niente: lo dulce de no hacer nada.", "Expresión italiana"),
    ("Quien siembra vientos recoge tempestades.", "Refrán"),
]

PALABRAS_ITALIANO = [
    ("Abbiocco", "El sueño que da después de comer mucho."),
    ("Magari", "¡Ojalá! También: a lo mejor, quizás."),
    ("Meriggiare", "Descansar a la sombra al mediodía."),
    ("Culaccino", "La marca que deja un vaso mojado en la mesa."),
    ("Struggimento", "Un anhelo melancólico, que consume por dentro."),
    ("Boh", "«Ni idea», casi siempre con un encogimiento de hombros."),
    ("Sprezzatura", "Elegancia que parece no costar ningún esfuerzo."),
    ("Menefreghista", "Al que todo le da igual."),
    ("Apericena", "Un aperitivo tan abundante que reemplaza la cena."),
    ("Pantofolaio", "Persona hogareña, que prefiere quedarse en pantuflas."),
    ("Furbo", "Astuto, pícaro, el que siempre encuentra el atajo."),
    ("Spaghettata", "Unos espaguetis improvisados con amigos, a deshoras."),
    ("Chiacchierare", "Charlar, platicar sin apuro."),
    ("Coccolare", "Mimar, apapachar."),
    ("Ciofeca", "Una bebida malísima; sobre todo, un café horrible."),
    ("Puntiglio", "Terquedad por puro orgullo."),
    ("Scirocco", "Viento cálido y húmedo que llega del sur."),
    ("Tizio, Caio e Sempronio", "Fulano, Mengano y Zutano."),
    ("In bocca al lupo", "¡Buena suerte! Se responde: «Crepi!»"),
    ("Ammazzacaffè", "El licor que se toma después del café."),
    ("Rompiscatole", "Persona pesada, que no deja de molestar."),
    ("Formicolio", "Hormigueo, como cuando se duerme una pierna."),
    ("Allora", "Entonces… o el «bueno…» con que se empieza a hablar."),
    ("Dai!", "¡Vamos! ¡Dale! También: ¡no puede ser!"),
    ("Gattara", "Persona que cuida y alimenta gatos callejeros."),
]

DATOS = [
    "El pulpo tiene tres corazones y la sangre azul.",
    "En algunas zonas, la Ciudad de México se hunde varias decenas de centímetros al año por la extracción de agua.",
    "Un día en Venus dura más que un año en Venus.",
    "La miel bien guardada prácticamente no se echa a perder.",
    "Los flamencos son rosados por los pigmentos de lo que comen.",
    "El ajolote, nativo de Xochimilco, puede regenerar patas completas.",
    "La Gran Pirámide de Cholula es la pirámide más grande del mundo por volumen.",
    "«Tomate» y «aguacate» vienen del náhuatl: tomatl y ahuacatl.",
    "Un rayo es unas cinco veces más caliente que la superficie del Sol.",
    "El cerebro gasta cerca del 20 % de la energía del cuerpo.",
    "La Luna se aleja de la Tierra unos 3,8 cm cada año.",
    "La Antártida es el desierto más grande del mundo.",
    "Hay más árboles en la Tierra que estrellas en la Vía Láctea.",
    "Los plátanos son ligeramente radiactivos por su potasio.",
    "Las huellas digitales de los koalas son casi idénticas a las humanas.",
    "Los cuervos pueden recordar una cara humana durante años.",
    "El pingüino emperador puede bucear a más de 500 metros de profundidad.",
    "El corazón de una ballena azul pesa unos 180 kilos.",
    "Las nutrias marinas se toman de las patas para no separarse mientras duermen.",
    "El animal nacional de Escocia es el unicornio.",
    "El primer Kindle salió en 2007 y se agotó en unas cinco horas y media.",
    "La Torre Eiffel puede crecer unos 15 cm en verano por el calor.",
    "Las abejas pueden aprender a reconocer rostros humanos.",
    "La palabra «chocolate» probablemente viene del náhuatl.",
    "Un caracol puede tener miles de dientes diminutos.",
]


def contenido_del_dia(n_dia: int):
    """Devuelve (titulo, texto_principal, texto_secundario) para el día n."""
    tipo = n_dia % 3
    vuelta = n_dia // 3
    if tipo == 0:
        frase, autor = FRASES[vuelta % len(FRASES)]
        return ("Frase del día", frase, "— " + autor)
    if tipo == 1:
        palabra, significado = PALABRAS_ITALIANO[vuelta % len(PALABRAS_ITALIANO)]
        return ("Palabra en italiano", palabra, significado)
    return ("¿Sabías que…?", DATOS[vuelta % len(DATOS)], "")
