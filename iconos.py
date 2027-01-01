ICONOS = {
    "leche": "🥛", "pan": "🥖", "plátano": "🍌", "manzana": "🍎", "naranja": "🍊",
    "pera": "🍐", "fresa": "🍓", "uva": "🍇", "kiwi": "🥝", "limón": "🍋",
    "aguacate": "🥑", "tomate": "🍅", "patata": "🥔", "cebolla": "🧅", "ajo": "🧄",
    "lechuga": "🥬", "zanahoria": "🥕", "pimiento": "🫑", "calabacín": "🥒", "berenjena": "🍆",
    "pepino": "🥒", "champiñón": "🍄", "brócoli": "🥦", "espinaca": "🥬", "maíz": "🌽",
    "huevo": "🥚", "aceite": "🫒", "pollo": "🍗", "carne": "🥩", "ternera": "🥩",
    "cerdo": "🥩", "lomo": "🥩", "solomillo": "🥩", "costilla": "🍖", "hamburguesa": "🍔",
    "salchicha": "🌭", "jamón": "🥓", "pavo": "🍗", "chorizo": "🥓", "queso": "🧀",
    "pescado": "🐟", "merluza": "🐟", "salmón": "🍣", "lubina": "🐟", "dorada": "🐟",
    "langostino": "🦐", "calamar": "🦑", "mejillón": "🦪", "bacalao": "🐟", "atún": "🥫",
    "sardina": "🥫", "yogur": "🥣", "mantequilla": "🧈", "nata": "🥛", "galleta": "🍪",
    "magdalena": "🧁", "cereal": "🥣", "arroz": "🍚", "pasta": "🍝", "macarrones": "🍝",
    "espagueti": "🍝", "lenteja": "🫘", "garbanzo": "🫘", "alubia": "🫘", "aceituna": "🫒",
    "sal": "🧂", "azúcar": "🍬", "harina": "🌾", "mayonesa": "🫙", "ketchup": "🍅",
    "café": "☕", "cacao": "🍫", "infusión": "🍵", "mermelada": "🍓", "miel": "🍯",
    "nuez": "🥜", "almendra": "🥜", "agua": "💧", "zumo": "🧃", "refresco": "🥤",
    "cola": "🥤", "cerveza": "🍺", "vino": "🍷", "guisante": "🫛", "croqueta": "🥟",
    "empanadilla": "🥟", "pizza": "🍕", "helado": "🍨", "papel": "🧻", "detergente": "🫧",
    "suavizante": "🧺", "lavavajillas": "🍽️", "lejía": "🧪", "fregasuelos": "🧹",
    "basura": "🗑️", "estropajo": "🧽", "servilleta": "🧻", "gel": "🧴", "champú": "🧴",
    "dientes": "🪥", "desodorante": "🧴", "jabón": "🧼", "crema": "🧴", "pañuelo": "🤧"
}

def get_ico(producto: str) -> str:
    pl = str(producto).lower()
    for clave, icono in ICONOS.items():
        if clave in pl:
            return icono
    return "🛒"


# Emojis disponibles en el selector de productos.
EMOJIS_SUGERIDOS = ['🍎', '🍌', '🍊', '🍋', '🍓', '🍇', '🍉', '🥑', '🍅', '🥕', '🥔', '🧅', '🥦', '🥬', '🍗', '🥩', '🥓', '🐟', '🦐', '🥚', '🥛', '🧀', '🧈', '🥖', '🥐', '🍞', '🍪', '🍫', '☕', '🍚', '🍝', '🥫', '🫒', '🧂', '💧', '🧃', '🥤', '🍷', '🍺', '🧻', '🧼', '🧽', '🧹', '🧴', '🪥', '🐾', '🛒', '📦']
