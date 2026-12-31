import time
from html import escape
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection
from iconos import get_ico

st.set_page_config(page_title="Lista de la compra", page_icon="📝", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Quicksand', sans-serif; }

/* Ocultar menú lateral, cabecera y elementos de Streamlit */
[data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
#MainMenu { visibility: hidden !important; }
.stAppDeployButton { display: none !important; }
footer { visibility: hidden !important; }
[data-testid="stHeaderActionElements"] { display: none !important; }
header[data-testid="stHeader"] { display: none !important; }

/* Contenedor principal a ancho completo real (100% pantalla sin límites) */
.main .block-container,
[data-testid="stMainBlockContainer"],
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > section,
[data-testid="stAppViewContainer"] > section > div,
section[data-testid="stMain"],
section[data-testid="stMain"] > div,
.block-container {
    width: 100% !important;
    max-width: 100% !important;
    min-width: 100% !important;
    box-sizing: border-box !important;
    padding-top: 0.75rem !important;
    padding-bottom: 1.5rem !important;
    padding-left: 0.75rem !important;
    padding-right: 0.75rem !important;
}

/* Reducir espacio vertical entre bloques y forzar ancho 100% en todos los contenedores */
[data-testid="stVerticalBlock"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stElementContainer"],
[data-testid="stLayoutWrapper"] {
    gap: 0.3rem !important;
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
}

/* =====================================================================
   BARRA SUPERIOR ALINEADA Y LIMPIA
   ===================================================================== */
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: flex-end !important;
    width: 100% !important;
    border-bottom: 1px solid rgba(130, 140, 150, 0.35);
    padding-bottom: 0 !important;
    margin-bottom: 0 !important;
    gap: 0.15rem !important;
}

/* Ocultar completamente los stElementContainer que contienen SOLO marcadores */
div[data-testid="stElementContainer"]:has(.top-bar-marker),
div[data-testid="stElementContainer"]:has(.tab-active-marker),
div[data-testid="stElementContainer"]:has(.act-row),
div[data-testid="stElementContainer"]:has(.btn-add-marker),
div[data-testid="stElementContainer"]:has(.qty-row-marker),
div[data-testid="stElementContainer"]:has(.qty-minus-marker),
div[data-testid="stElementContainer"]:has(.qty-plus-marker),
div[data-testid="stElementContainer"]:has(.prod-name-marker),
div[data-testid="stElementContainer"]:has(.grid-row),
div[data-testid="stElementContainer"]:has(.item-row:empty) {
    display: none !important;
}

/* Proporciones columnas barra superior: [Lista] [Catálogo] [Gestionar listas ▾] [⊞] */
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) > div:nth-child(1) { flex: 1.35 1 0% !important; min-width: 0 !important; }
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) > div:nth-child(2) { flex: 1.15 1 0% !important; min-width: 0 !important; }
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) > div:nth-child(3) { flex: 1.65 1 0% !important; min-width: 0 !important; }
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) > div:nth-child(4) { flex: 0 0 46px !important; min-width: 46px !important; }

div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) button,
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) div[data-testid="stPopover"] > button {
    background: transparent !important;
    border: none !important;
    border-bottom: 3px solid transparent !important;
    box-shadow: none !important;
    border-radius: 0 !important;
    padding: 0 0.2rem !important;
    margin: 0 0 -1px 0 !important;
    height: 2.25rem !important;
    min-height: 2.25rem !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    color: var(--text-color, inherit) !important;
    opacity: 0.72;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    white-space: nowrap !important;
}

div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) button div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) button p,
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) div[data-testid="stPopover"] > button div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) div[data-testid="stPopover"] > button p {
    height: auto !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
    color: var(--text-color, inherit) !important;
    line-height: 1.2 !important;
}

div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) div[data-testid="stColumn"]:has(.tab-active-marker) button {
    opacity: 1 !important;
    font-weight: 700 !important;
    border-bottom: 3px solid #2D6A4F !important;
}

div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) div[data-testid="stPopover"] > button {
    opacity: 0.88 !important;
    font-size: 0.82rem !important;
}
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) > div:nth-child(4) button {
    opacity: 1 !important;
    font-size: 1.25rem !important;
    width: 46px !important;
    min-width: 46px !important;
    padding: 0 !important;
}

/* =====================================================================
   FILA DE ACCIONES PEGADA JUSTO DEBAJO DE LA LÍNEA DIVISORIA
   ===================================================================== */
div[data-testid="stHorizontalBlock"]:has(.act-row) {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    width: 100% !important;
    margin-top: -0.15rem !important;
    padding-top: 0 !important;
    margin-bottom: 0.15rem !important;
    align-items: center !important;
    justify-content: space-between !important;
}
div[data-testid="stHorizontalBlock"]:has(.act-row) > div[data-testid="stColumn"] {
    display: flex !important;
    align-items: center !important;
    min-width: 0 !important;
}
div[data-testid="stHorizontalBlock"]:has(.act-row) > div:nth-child(1) {
    flex: 1.35 1 0% !important;
    justify-content: flex-start !important;
}
div[data-testid="stHorizontalBlock"]:has(.act-row) > div:nth-child(2) {
    flex: 0.9 1 0% !important;
    justify-content: flex-end !important;
}

div[data-testid="stHorizontalBlock"]:has(.act-row) button {
    margin: 0 !important;
    height: 2rem !important;
    min-height: 2rem !important;
}

/* Botón Añadir productos: sin recuadro y texto pegado justo al círculo verde + */
div[data-testid="stColumn"]:has(.btn-add-marker) div[data-testid="stButton"],
div[data-testid="stColumn"]:has(.btn-add-marker) button {
    width: auto !important;
    max-width: 100% !important;
}
div[data-testid="stColumn"]:has(.btn-add-marker) button {
    background: transparent !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    color: var(--text-color, inherit) !important;
    font-size: 0.86rem !important;
    font-weight: 600 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 5px !important;
}
div[data-testid="stColumn"]:has(.btn-add-marker) button::before {
    content: "+";
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: 0 0 20px;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background-color: #2D6A4F;
    color: white;
    font-weight: 700;
    font-size: 0.95rem;
    line-height: 1;
    margin: 0 !important;
}
div[data-testid="stColumn"]:has(.btn-add-marker) button > div,
div[data-testid="stColumn"]:has(.btn-add-marker) button div[data-testid="stMarkdownContainer"],
div[data-testid="stColumn"]:has(.btn-add-marker) button p {
    display: inline-block !important;
    width: auto !important;
    flex: 0 0 auto !important;
    height: auto !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    text-align: left !important;
    color: var(--text-color, inherit) !important;
}

/* =====================================================================
   MODO LISTA: CONTENEDOR DE PRODUCTO (ANCHO 100% Y ALTO 60PX)
   ===================================================================== */
div[data-testid="stHorizontalBlock"]:has(.item-row) {
    box-sizing: border-box !important;
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    gap: 14px !important;
    width: 100% !important;
    min-width: 100% !important;
    max-width: 100% !important;
    height: auto !important;
    min-height: 60px !important;
    margin: 4px 0 !important;
    padding: 0 0 4px 0 !important;
    border-bottom: 1px solid rgba(130, 140, 150, 0.18) !important;
}

/* Envoltorios de Streamlit: el ancho completo corresponde a la fila,
   no al selector de cantidad ni a una columna individual. */
div[data-testid="stVerticalBlock"]:has(> div > div[data-testid="stHorizontalBlock"]:has(.item-row)),
div[data-testid="stElementContainer"]:has(> div > div[data-testid="stHorizontalBlock"]:has(.item-row)) {
    box-sizing: border-box !important;
    width: 100% !important;
    min-width: 100% !important;
    max-width: 100% !important;
}

/* Columna del icono: siempre 60px. */
div[data-testid="stHorizontalBlock"]:has(.item-row) > div[data-testid="stColumn"]:first-child {
    box-sizing: border-box !important;
    flex: 0 0 60px !important;
    width: 60px !important;
    min-width: 60px !important;
    max-width: 60px !important;
    height: 60px !important;
    min-height: 60px !important;
    padding: 0 !important;
    margin: 0 !important;
}

/* Columna de contenido: todo el espacio restante después del icono y gap. */
div[data-testid="stHorizontalBlock"]:has(.item-row) > div[data-testid="stColumn"]:last-child {
    box-sizing: border-box !important;
    flex: 1 1 0% !important;
    width: calc(100% - 74px) !important;
    min-width: 0 !important;
    max-width: calc(100% - 74px) !important;
    height: auto !important;
    min-height: 60px !important;
    padding: 0 !important;
    margin: 0 !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
    overflow: visible !important;
}

/* Hijo directo 1 (Columna del icono): 60px x 60px */
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:first-child {
    flex: 0 0 60px !important;
    width: 60px !important;
    min-width: 60px !important;
    max-width: 60px !important;
    height: 60px !important;
    min-height: 60px !important;
    max-height: 60px !important;
    padding: 0 !important;
    margin: 0 !important;
}
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:first-child [data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:first-child [data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:first-child [data-testid="stMarkdown"] {
    width: 60px !important;
    height: 60px !important;
    min-height: 60px !important;
    max-height: 60px !important;
    margin: 0 !important;
    padding: 0 !important;
    gap: 0 !important;
}

.item-icon-60 {
    box-sizing: border-box !important;
    width: 60px !important;
    height: 60px !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    background: transparent !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    font-size: 2.65rem !important;
    line-height: 1 !important;
}

/* Hijo directo 2 (Columna derecha): 100% del resto de pantalla y 60px de alto */
div[data-testid="stHorizontalBlock"]:has(.item-row) > div[data-testid="stColumn"]:last-child {
    box-sizing: border-box !important;
    flex: 0 0 calc(100% - 60px) !important;
    width: calc(100% - 60px) !important;
    min-width: calc(100% - 60px) !important;
    max-width: calc(100% - 60px) !important;
    height: 60px !important;
    min-height: 60px !important;
    max-height: 60px !important;
    padding: 0 0 0 14px !important;
    margin: 0 !important;
    box-sizing: border-box !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
}
/* En la columna derecha hay dos elementos apilados: nombre y selector.
   No fijar sus envoltorios a 60px, porque eso expulsa el selector. */
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child > div,
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child [data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child [data-testid="stVerticalBlockBorderWrapper"] {
    display: flex !important;
    flex-direction: column !important;
    align-items: stretch !important;
    justify-content: center !important;
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
    height: auto !important;
    min-height: 0 !important;
    max-height: none !important;
    gap: 2px !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
}
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child [data-testid="stElementContainer"] {
    box-sizing: border-box !important;
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
    height: auto !important;
    min-height: 0 !important;
    max-height: none !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
}
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child > *,
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child > * > *,
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child [data-testid="stVerticalBlock"] > * {
    box-sizing: border-box !important;
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
    overflow: visible !important;
}

/* LÍNEA 1: Nombre del producto en una sola línea a ancho completo */
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"],
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button {
    width: 100% !important;
    min-width: 0 !important;
    max-width: 100% !important;
    margin: 0 !important;
    padding: 0 !important;
}
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button,
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button:hover,
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button:focus,
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button:active {
    background: transparent !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    border-radius: 0 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    height: 23px !important;
    min-height: 23px !important;
    max-height: 23px !important;
    color: var(--text-color, inherit) !important;
    font-weight: 700 !important;
    font-size: 1.02rem !important;
    line-height: 1.2 !important;
    text-align: left !important;
    white-space: nowrap !important;
    word-break: keep-all !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button > div,
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"]:has(.item-row) > div:last-child div[data-testid="stButton"] > button p {
    display: block !important;
    width: 100% !important;
    max-width: 100% !important;
    height: auto !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    line-height: 1.2 !important;
    text-align: left !important;
    white-space: nowrap !important;
    word-break: keep-all !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    color: var(--text-color, inherit) !important;
}

.prod-name-static {
    display: block !important;
    width: 100% !important;
    max-width: 100% !important;
    font-weight: 700;
    font-size: 1.02rem;
    line-height: 1.2;
    height: 23px;
    white-space: nowrap !important;
    word-break: keep-all !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    text-align: left;
    margin: 0;
    padding: 0;
    border: none !important;
}

/* =====================================================================
   LÍNEA 2: CONTROL DE CANTIDAD [- | valor | +] (143px x 26px)
   ===================================================================== */
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) {
    position: relative !important;
    z-index: 1 !important;
    box-sizing: border-box !important;
    flex: 0 0 143px !important;
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: stretch !important;
    gap: 0 !important;
    width: 143px !important;
    min-width: 143px !important;
    max-width: 143px !important;
    height: 26px !important;
    min-height: 26px !important;
    max-height: 26px !important;
    margin: 0 !important;
    padding: 0 !important;
    border: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-radius: 7px !important;
    overflow: hidden !important;
    background-color: rgba(130, 140, 150, 0.05) !important;
}
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) > div {
    flex: 1 1 0% !important;
    width: auto !important;
    min-width: 0 !important;
    max-width: none !important;
    height: 23px !important;
    min-height: 23px !important;
    max-height: 23px !important;
    padding: 0 !important;
    margin: 0 !important;
    display: flex !important;
    align-items: stretch !important;
}

div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) [data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) [data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) [data-testid="stButton"],
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) [data-testid="stMarkdown"] {
    margin: 0 !important;
    padding: 0 !important;
    gap: 0 !important;
    width: 100% !important;
    min-width: 100% !important;
    height: 23px !important;
    min-height: 23px !important;
    max-height: 23px !important;
}

div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) > div:first-child button,
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) > div:last-child button {
    border-radius: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
    width: 100% !important;
    min-width: 0 !important;
    height: 23px !important;
    min-height: 23px !important;
    max-height: 23px !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    background-color: transparent !important;
    color: var(--text-color, inherit) !important;
    font-weight: 700 !important;
    font-size: 1.05rem !important;
    line-height: 1 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    overflow: visible !important;
    text-overflow: unset !important;
}
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) > div:first-child button {
    border-right: 1px solid rgba(130, 140, 150, 0.45) !important;
}
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) > div:last-child button {
    border-left: 1px solid rgba(130, 140, 150, 0.45) !important;
}
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) button > div,
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) button div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) button p {
    margin: 0 !important;
    padding: 0 !important;
    width: auto !important;
    height: auto !important;
    min-height: 0 !important;
    line-height: 1 !important;
    overflow: visible !important;
    text-overflow: unset !important;
    color: var(--text-color, inherit) !important;
}

.qty-box {
    box-sizing: border-box !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: 100% !important;
    height: 23px !important;
    min-height: 23px !important;
    max-height: 23px !important;
    margin: 0 !important;
    padding: 0 !important;
    background-color: rgba(130, 140, 150, 0.14);
    border: none !important;
    font-weight: 700;
    font-size: 0.9rem;
    line-height: 1;
    color: var(--text-color, inherit);
}

/* Vista cuadrícula en 2 columnas reales en móvil */
div[data-testid="stHorizontalBlock"]:has(.grid-row) {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    width: 100% !important;
    gap: 0.5rem !important;
}
div[data-testid="stHorizontalBlock"]:has(.grid-row) > div {
    flex: 1 1 50% !important;
    min-width: 0 !important;
}
div[data-testid="stHorizontalBlock"]:has(.grid-row) div[data-testid="stHorizontalBlock"]:has(.qty-row-marker) {
    margin: 0 auto !important;
}

.cat-header {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #52796F;
    margin-top: 10px;
    margin-bottom: 4px;
    border-bottom: 1px solid rgba(130, 140, 150, 0.25);
    padding-bottom: 2px;
    width: 100% !important;
}

/* Botones generales tipo píldora compacta */
.stButton > button {
    border-radius: 999px !important;
    padding: 0.15rem 0.65rem !important;
    min-height: 2rem !important;
    height: 2rem !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    line-height: 1 !important;
}

/* Tarjeta modo cuadrícula */
.icon-card {
    background: rgba(130, 140, 150, 0.08);
    border: 1px solid rgba(130, 140, 150, 0.22);
    border-radius: 14px;
    padding: 8px 4px;
    text-align: center;
    margin-bottom: 4px;
    display: flex;
    flex-direction: column;
    align-items: center;
}
.icon-card-emoji {
    width: 60px;
    height: 60px;
    font-size: 2.15rem;
    line-height: 60px;
    display: flex;
    align-items: center;
    justify-content: center;
}
.icon-card-title {
    font-weight: 700;
    font-size: 0.82rem;
    margin-top: 2px;
    max-width: 100%;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.carrito-badge {
    font-size: 0.78rem;
    font-weight: 600;
    color: #52796F;
    margin-top: 0 !important;
    margin-bottom: 4px !important;
}
</style>""", unsafe_allow_html=True)

conn = st.connection("gsheets", type=GSheetsConnection)
COLS = ["producto", "categoria", "cantidad", "en_carrito", "nombre_lista"]

def parse_cant(v):
    try:
        return max(1, int(float(str(v).strip())))
    except (TypeError, ValueError, OverflowError):
        return 1


def parse_bool(v):
    """Interpreta valores booleanos habituales devueltos por Google Sheets."""
    if isinstance(v, bool):
        return v
    if pd.isna(v):
        return False
    if isinstance(v, (int, float)):
        return bool(v)
    return str(v).strip().casefold() in {"true", "1", "sí", "si", "yes", "y"}


def normalizar_texto(v, defecto=""):
    if pd.isna(v):
        return defecto
    return str(v).strip() or defecto


def leer_google():
    """Carga hojas y normaliza columnas para tolerar hojas incompletas."""
    lst = conn.read(worksheet="ListaActual", ttl=0)
    cat = conn.read(worksheet="Catalogo", ttl=0)
    if lst is None or lst.empty:
        lst = pd.DataFrame(columns=COLS)
    else:
        lst = lst.dropna(how="all").copy()
        for col, default in (("producto", ""), ("categoria", "Otros"),
                             ("cantidad", 1), ("en_carrito", False),
                             ("nombre_lista", "General")):
            if col not in lst.columns:
                lst[col] = default
        lst["nombre_lista"] = lst["nombre_lista"].apply(lambda x: normalizar_texto(x, "General"))
        lst["producto"] = lst["producto"].apply(lambda x: normalizar_texto(x))
        lst["categoria"] = lst["categoria"].apply(lambda x: normalizar_texto(x, "Otros"))
        lst["cantidad"] = lst["cantidad"].apply(parse_cant)
        lst["en_carrito"] = lst["en_carrito"].apply(parse_bool)
        # Las filas centinela permiten conservar listas vacías sin crear otra pestaña.
        nombres_guardados = set(lst.loc[lst["producto"] == "__LISTA_VACIA__", "nombre_lista"].tolist())
        lst = lst[lst["producto"] != "__LISTA_VACIA__"].copy()
        lst = lst[lst["producto"] != ""].copy()
        if not lst.empty:
            lst = lst.groupby(COLS[:2] + ["en_carrito", "nombre_lista"], as_index=False)["cantidad"].sum()[COLS]
        else:
            lst = pd.DataFrame(columns=COLS)

    if cat is None or cat.empty:
        cat = pd.DataFrame(columns=["producto", "categoria", "veces_comprado"])
    else:
        cat = cat.dropna(how="all").copy()
        for col, default in (("producto", ""), ("categoria", "Otros"), ("veces_comprado", 1)):
            if col not in cat.columns:
                cat[col] = default
        cat["producto"] = cat["producto"].apply(lambda x: normalizar_texto(x))
        cat["categoria"] = cat["categoria"].apply(lambda x: normalizar_texto(x, "Otros"))
        cat["veces_comprado"] = pd.to_numeric(cat["veces_comprado"], errors="coerce").fillna(1).clip(lower=0).astype(int)
        cat = cat[cat["producto"] != ""].copy()
        cat = cat[["producto", "categoria", "veces_comprado"]]

    st.session_state.todas = lst
    st.session_state.cat = cat
    st.session_state.pendiente_listas = False
    st.session_state.pendiente_cat = False
    nombres = sorted(set(lst["nombre_lista"].tolist()) | locals().get("nombres_guardados", set())) or ["General"]
    st.session_state.listas = nombres


def datos_lista_para_guardar(df):
    """Incluye filas técnicas para que las listas sin productos sobrevivan."""
    resultado = df.reindex(columns=COLS).copy()
    nombres = st.session_state.get("listas", ["General"])
    existentes = set(resultado["nombre_lista"].dropna().astype(str)) if not resultado.empty else set()
    vacias = [n for n in nombres if n not in existentes]
    if vacias:
        sentinelas = pd.DataFrame([
            {"producto": "__LISTA_VACIA__", "categoria": "", "cantidad": 1,
             "en_carrito": False, "nombre_lista": nombre}
            for nombre in vacias
        ])
        resultado = pd.concat([resultado, sentinelas], ignore_index=True)
    return resultado.reindex(columns=COLS)


def sync_pendiente(forzar=False):
    """Guarda cada hoja pendiente de forma independiente; no pierde el segundo guardado."""
    if st.session_state.get("pendiente_listas"):
        conn.update(worksheet="ListaActual", data=datos_lista_para_guardar(st.session_state.todas))
        st.session_state.pendiente_listas = False
    if st.session_state.get("pendiente_cat"):
        conn.update(worksheet="Catalogo", data=st.session_state.cat.reindex(
            columns=["producto", "categoria", "veces_comprado"]
        ))
        st.session_state.pendiente_cat = False
    st.session_state.ultimo_guardado = time.time()


def save_listas(df, urgente=False):
    st.session_state.todas = df.reindex(columns=COLS).copy()
    st.session_state.pendiente_listas = True
    sync_pendiente(forzar=True)


def save_cat(df, urgente=False):
    st.session_state.cat = df.reindex(columns=["producto", "categoria", "veces_comprado"]).copy()
    st.session_state.pendiente_cat = True
    sync_pendiente(forzar=True)

if "todas" not in st.session_state:
    leer_google()
if "comprando" not in st.session_state:
    st.session_state.comprando = False
if "vista" not in st.session_state:
    st.session_state.vista = "Lista"
if "lista_activa" not in st.session_state:
    st.session_state.lista_activa = st.session_state.listas[0]
if st.session_state.lista_activa not in st.session_state.listas:
    st.session_state.lista_activa = st.session_state.listas[0]

if "siguiente_lista" in st.session_state:
    st.session_state.lista_activa = st.session_state.pop("siguiente_lista")

def add_item(prod, cat, cant, l_act, urgente=False):
    pf, cf, cn = prod.strip(), cat.strip(), parse_cant(cant)
    df = st.session_state.todas.copy()
    m = (df["nombre_lista"] == l_act) & (df["producto"].str.lower() == pf.lower())
    if m.any():
        i = df[m].index[0]
        df.at[i, "cantidad"] = parse_cant(df.at[i, "cantidad"]) + cn
        df.at[i, "en_carrito"] = False
    else:
        df = pd.concat([df, pd.DataFrame([{"producto": pf, "categoria": cf, "cantidad": cn, "en_carrito": False, "nombre_lista": l_act}])], ignore_index=True)
    save_listas(df, urgente=urgente)
    cdf = st.session_state.cat.copy()
    mc = cdf["producto"].str.lower() == pf.lower()
    if mc.any():
        ic = cdf[mc].index[0]
        cdf.at[ic, "veces_comprado"] += 1
        cdf.at[ic, "categoria"] = cf
    else:
        cdf = pd.concat([cdf, pd.DataFrame([{"producto": pf, "categoria": cf, "veces_comprado": 1}])], ignore_index=True)
    save_cat(cdf, urgente=urgente)

def mod_cant(idx, delta):
    df = st.session_state.todas.copy()
    nc = parse_cant(df.at[idx, "cantidad"]) + delta
    df = df.drop(index=idx).reset_index(drop=True) if nc <= 0 else df.assign(cantidad=df["cantidad"].mask(df.index == idx, nc))
    save_listas(df, urgente=False)

@st.dialog("Añadir a la lista")
def modal_add(l_act):
    cat_df = st.session_state.cat
    t1, t2 = st.tabs(["Habituales", "Producto nuevo"])
    with t1:
        ops, mp = ["Elige un producto..."], {}
        for _, r in cat_df.sort_values(by=["categoria", "veces_comprado", "producto"], ascending=[True, False, True]).iterrows():
            et = f"{get_ico(r['producto'])} [{r['categoria']}] {r['producto']} (x{r['veces_comprado']})"
            ops.append(et)
            mp[et] = (r["producto"], r["categoria"])
        s = st.selectbox("Producto:", ops)
        ch = st.number_input("Cantidad:", min_value=1, value=1, key="ch")
        if st.button("Añadir", type="primary", width="stretch") and s != "Elige un producto...":
            add_item(mp[s][0], mp[s][1], ch, l_act, urgente=True)
            st.rerun()
    with t2:
        cs = sorted(list(set(cat_df["categoria"].dropna().tolist() + ["Frutería", "Lácteos", "Limpieza", "Despensa", "Carnicería", "Panadería"])))
        pn = st.text_input("Producto:", placeholder="Ej. Aguacates")
        cn = st.number_input("Cantidad:", min_value=1, value=1, key="cn")
        c_sel = st.selectbox("Categoría:", cs)
        c_new = st.text_input("O nueva categoría:")
        if st.button("Guardar", type="primary", width="stretch") and pn.strip():
            add_item(pn, c_new.strip() or c_sel, cn, l_act, urgente=True)
            st.rerun()

@st.dialog("Editar producto")
def modal_edit(idx, row):
    todas = st.session_state.todas
    nn = st.text_input("Producto:", value=row["producto"])
    nc = st.text_input("Categoría:", value=row["categoria"])
    b1, b2 = st.columns(2)
    if b1.button("Guardar", type="primary", width="stretch") and nn.strip() and nc.strip():
        producto_anterior = str(row["producto"]).strip()
        producto_nuevo = nn.strip()
        categoria_nueva = nc.strip()
        todas.at[idx, "producto"] = producto_nuevo
        todas.at[idx, "categoria"] = categoria_nueva
        save_listas(todas, urgente=True)

        # Mantiene el catálogo coherente cuando se renombra o recategoriza un producto.
        catalogo = st.session_state.cat.copy()
        mask_anterior = catalogo["producto"].str.casefold() == producto_anterior.casefold()
        mask_nuevo = catalogo["producto"].str.casefold() == producto_nuevo.casefold()
        if mask_anterior.any():
            if mask_nuevo.any() and producto_anterior.casefold() != producto_nuevo.casefold():
                catalogo = catalogo[~mask_anterior].copy()
            else:
                catalogo.loc[mask_anterior, "producto"] = producto_nuevo
                catalogo.loc[mask_anterior, "categoria"] = categoria_nueva
            save_cat(catalogo, urgente=True)
        st.rerun()
    if b2.button("Eliminar", width="stretch"):
        save_listas(todas.drop(index=idx).reset_index(drop=True), urgente=True)
        st.rerun()

def render_qty_control(cant_val, key_prefix, on_minus, on_plus):
    c_m, c_q, c_p = st.columns([1, 1, 1])
    with c_m:
        st.markdown('<span class="qty-row-marker qty-minus-marker"></span>', unsafe_allow_html=True)
        if st.button("−", key=f"{key_prefix}_m", width="stretch"):
            on_minus()
            st.rerun()
    with c_q:
        st.markdown(f'<div class="qty-box">{cant_val}</div>', unsafe_allow_html=True)
    with c_p:
        st.markdown('<span class="qty-plus-marker"></span>', unsafe_allow_html=True)
        if st.button("+", key=f"{key_prefix}_p", width="stretch"):
            on_plus()
            st.rerun()

todas, cat_df = st.session_state.todas, st.session_state.cat
l_act = st.session_state.lista_activa

# BARRA SUPERIOR ÚNICA: [Lista activa] | [Catálogo] | [Gestionar listas ▾] | [⊞]
col_t_lista, col_t_cat, col_t_gest, col_t_view = st.columns([1.35, 1.15, 1.65, 0.55])

with col_t_lista:
    marca_l = "top-bar-marker tab-active-marker" if st.session_state.vista != "Catalogo" else "top-bar-marker"
    st.markdown(f'<span class="{marca_l}"></span>', unsafe_allow_html=True)
    if st.button(l_act, width="stretch", key="tab_btn_lista"):
        st.session_state.vista = "Lista"
        st.rerun()

with col_t_cat:
    if st.session_state.vista == "Catalogo":
        st.markdown('<span class="tab-active-marker"></span>', unsafe_allow_html=True)
    if st.button("Catálogo", width="stretch", key="tab_btn_cat"):
        st.session_state.vista = "Catalogo"
        st.rerun()

with col_t_gest:
    with st.popover("Gestionar listas", width="stretch"):
        sel_l = st.selectbox(
            "Cambiar lista activa:",
            st.session_state.listas,
            index=st.session_state.listas.index(l_act),
            key="pop_sel_lista"
        )
        if sel_l != l_act:
            st.session_state.siguiente_lista = sel_l
            st.rerun()

        st.divider()
        nn = st.text_input("Nueva lista:", placeholder="Ej. Mercadona", key="pop_nn")
        if st.button("Crear lista", type="primary", width="stretch", key="pop_btn_crear") and nn.strip():
            nl = nn.strip()
            st.session_state.listas = sorted(list(set(st.session_state.listas + [nl])))
            st.session_state.siguiente_lista = nl
            st.session_state.pendiente_listas = True
            sync_pendiente(forzar=True)
            st.rerun()

        st.divider()
        nc = st.text_input("Duplicar actual como:", value=f"{l_act} (Copia)", key="pop_nc")
        if st.button("Duplicar lista", width="stretch", key="pop_btn_dup") and nc.strip():
            dl = nc.strip()
            orig = todas[todas["nombre_lista"] == l_act].copy()
            if not orig.empty:
                orig["nombre_lista"], orig["en_carrito"] = dl, False
                save_listas(pd.concat([todas[todas["nombre_lista"] != dl], orig], ignore_index=True), urgente=True)
            st.session_state.listas = sorted(list(set(st.session_state.listas + [dl])))
            st.session_state.siguiente_lista = dl
            st.session_state.pendiente_listas = True
            sync_pendiente(forzar=True)
            st.rerun()

        st.divider()
        if st.button("Cargar Top 15 habituales", width="stretch", key="pop_top15") and not cat_df.empty:
            top = cat_df.sort_values(by=["veces_comprado", "producto"], ascending=[False, True]).head(15)
            df_tmp = st.session_state.todas.copy()
            for _, r in top.iterrows():
                pf, cf = r["producto"], r["categoria"]
                m = (df_tmp["nombre_lista"] == l_act) & (df_tmp["producto"].str.lower() == pf.lower())
                if not m.any():
                    df_tmp = pd.concat([df_tmp, pd.DataFrame([{"producto": pf, "categoria": cf, "cantidad": 1, "en_carrito": False, "nombre_lista": l_act}])], ignore_index=True)
            save_listas(df_tmp, urgente=True)
            st.rerun()

        if st.button(f"Vaciar '{l_act}'", width="stretch", key="pop_vaciar"):
            save_listas(todas[todas["nombre_lista"] != l_act].reset_index(drop=True), urgente=True)
            st.rerun()

        if len(st.session_state.listas) > 1:
            if st.button(f"Eliminar '{l_act}'", width="stretch", key="pop_elim"):
                save_listas(todas[todas["nombre_lista"] != l_act].reset_index(drop=True), urgente=True)
                st.session_state.listas.remove(l_act)
                st.session_state.siguiente_lista = st.session_state.listas[0]
                st.session_state.pendiente_listas = True
                sync_pendiente(forzar=True)
                st.rerun()

        st.divider()
        if st.button("Sincronizar Drive", width="stretch", key="pop_sync"):
            sync_pendiente(forzar=True)
            leer_google()
            st.toast("Sincronizado con Drive")
            st.rerun()

es_iconos = st.session_state.get("modo_iconos", False)
icono_toggle = "☰" if es_iconos else "⊞"
ayuda_toggle = "Vista lista" if es_iconos else "Vista iconos"
with col_t_view:
    if st.button(icono_toggle, help=ayuda_toggle, width="stretch", key="btn_toggle_view"):
        st.session_state.modo_iconos = not es_iconos
        st.rerun()

ldf = todas[todas["nombre_lista"] == l_act].copy()
pend = ldf[~ldf["en_carrito"]] if not ldf.empty else pd.DataFrame()
comp = ldf[ldf["en_carrito"]] if not ldf.empty else pd.DataFrame()

# ==========================================
# VISTA 1: LISTA ACTUAL
# ==========================================
if st.session_state.vista != "Catalogo":
    b_add, b_comp = st.columns([1.35, 0.9])
    with b_add:
        st.markdown('<span class="act-row btn-add-marker"></span>', unsafe_allow_html=True)
        if st.button("Añadir productos", key="b_add_top"):
            modal_add(l_act)

    with b_comp:
        if st.button(
            "Comprando",
            type="primary" if st.session_state.comprando else "secondary",
            width="stretch",
            key="b_comp_top"
        ):
            st.session_state.comprando = not st.session_state.comprando
            st.rerun()

    estado_sync = " · Guardando..." if st.session_state.get("pendiente_listas") else ""
    st.markdown(f'<div class="carrito-badge">En carrito: {len(comp)} / {len(ldf)}{estado_sync}</div>', unsafe_allow_html=True)

    if ldf.empty:
        st.info("Lista vacía. Pulsa + Añadir productos arriba.")
    else:
        for cat in sorted(pend["categoria"].unique()):
            st.markdown(f'<div class="cat-header">{escape(str(cat))}</div>', unsafe_allow_html=True)
            ic = pend[pend["categoria"] == cat].sort_values(by="producto")
            if es_iconos:
                rows_list = list(ic.iterrows())
                for start in range(0, len(rows_list), 2):
                    cols = st.columns(2)
                    for offset in range(2):
                        if start + offset < len(rows_list):
                            idx, r = rows_list[start + offset]
                            with cols[offset]:
                                st.markdown('<span class="grid-row"></span>', unsafe_allow_html=True)
                                st.markdown(f'<div class="icon-card"><div class="icon-card-emoji">{get_ico(r["producto"])}</div><div class="icon-card-title">{escape(str(r["producto"]))}</div></div>', unsafe_allow_html=True)
                                if st.session_state.comprando:
                                    if st.button(f"Coger ({r['cantidad']})", key=f"c_{idx}", width="stretch"):
                                        todas.at[idx, "en_carrito"] = True
                                        save_listas(todas, urgente=False)
                                        st.rerun()
                                else:
                                    render_qty_control(
                                        r["cantidad"],
                                        f"ic_{idx}",
                                        lambda i=idx: mod_cant(i, -1),
                                        lambda i=idx: mod_cant(i, 1)
                                    )
            else:
                for idx, r in ic.iterrows():
                    if st.session_state.comprando:
                        if st.checkbox(f"{get_ico(r['producto'])} **{r['producto']}** ({r['cantidad']})", key=f"k_{l_act}_{idx}"):
                            todas.at[idx, "en_carrito"] = True
                            save_listas(todas, urgente=False)
                            st.rerun()
                    else:
                        c_ico, c_body = st.columns([60, 1], gap="small")
                        with c_ico:
                            st.markdown(f'<div class="item-row item-icon-60">{get_ico(r["producto"])}</div>', unsafe_allow_html=True)
                        with c_body:
                            st.markdown('<span class="prod-name-marker"></span>', unsafe_allow_html=True)
                            if st.button(r["producto"], key=f"et_{idx}", width="stretch"):
                                modal_edit(idx, r)
                            render_qty_control(
                                r["cantidad"],
                                f"ls_{idx}",
                                lambda i=idx: mod_cant(i, -1),
                                lambda i=idx: mod_cant(i, 1)
                            )

        if not comp.empty:
            st.write("")
            with st.expander(f"En el carrito ({len(comp)})", expanded=st.session_state.comprando):
                for idx, r in comp.iterrows():
                    if not st.checkbox(f"{get_ico(r['producto'])} ~~{r['producto']} ({r['cantidad']})~~", value=True, key=f"u_{l_act}_{idx}"):
                        todas.at[idx, "en_carrito"] = False
                        save_listas(todas, urgente=False)
                        st.rerun()
                if st.button("Finalizar compra (Limpiar tachados)", type="primary", width="stretch"):
                    save_listas(todas[~((todas["nombre_lista"] == l_act) & (todas["en_carrito"]))].reset_index(drop=True), urgente=True)
                    st.rerun()

# ==========================================
# VISTA 2: CATÁLOGO
# ==========================================
else:
    st.markdown(f'<div class="carrito-badge">Añadiendo a: <b>{escape(str(l_act))}</b></div>', unsafe_allow_html=True)
    for cat in sorted(cat_df["categoria"].unique()):
        st.markdown(f'<div class="cat-header">{escape(str(cat))}</div>', unsafe_allow_html=True)
        ic = cat_df[cat_df["categoria"] == cat].sort_values(by=["veces_comprado", "producto"], ascending=[False, True])
        if es_iconos:
            rows_list = list(ic.iterrows())
            for start in range(0, len(rows_list), 2):
                cols = st.columns(2)
                for offset in range(2):
                    if start + offset < len(rows_list):
                        idx, r = rows_list[start + offset]
                        en_l = ldf[ldf["producto"].str.lower() == r["producto"].lower()]
                        ca_num = int(en_l["cantidad"].iloc[0]) if not en_l.empty else 0
                        with cols[offset]:
                            st.markdown('<span class="grid-row"></span>', unsafe_allow_html=True)
                            st.markdown(f'<div class="icon-card"><div class="icon-card-emoji">{get_ico(r["producto"])}</div><div class="icon-card-title">{escape(str(r["producto"]))}</div></div>', unsafe_allow_html=True)
                            if ca_num > 0:
                                idx_l = en_l.index[0]
                                render_qty_control(
                                    ca_num,
                                    f"cic_{idx}",
                                    lambda i=idx_l: mod_cant(i, -1),
                                    lambda i=idx_l: mod_cant(i, 1)
                                )
                            else:
                                if st.button("+ Añadir", key=f"cia_{idx}", width="stretch"):
                                    add_item(r["producto"], cat, 1, l_act, urgente=False)
                                    st.rerun()
        else:
            for idx, r in ic.iterrows():
                en_l = ldf[ldf["producto"].str.lower() == r["producto"].lower()]
                ca_num = int(en_l["cantidad"].iloc[0]) if not en_l.empty else 0
                c_ico, c_body = st.columns([60, 1], gap="small")
                with c_ico:
                    st.markdown(f'<div class="item-row item-icon-60">{get_ico(r["producto"])}</div>', unsafe_allow_html=True)
                with c_body:
                    st.markdown(f'<div class="prod-name-static">{escape(str(r["producto"]))}</div>', unsafe_allow_html=True)
                    if ca_num > 0:
                        idx_l = en_l.index[0]
                        render_qty_control(
                            ca_num,
                            f"cls_{idx}",
                            lambda i=idx_l: mod_cant(i, -1),
                            lambda i=idx_l: mod_cant(i, 1)
                        )
                    else:
                        if st.button("+ Añadir", key=f"ca_{idx}"):
                            add_item(r["producto"], cat, 1, l_act, urgente=False)
                            st.rerun()

sync_pendiente(forzar=False)
