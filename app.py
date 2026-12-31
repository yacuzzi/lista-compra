import time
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

/* Ancho completo 100% real en Streamlit Cloud */
.main .block-container,
[data-testid="stMainBlockContainer"],
[data-testid="stAppViewContainer"],
section[data-testid="stMain"],
.block-container {
    width: 100% !important;
    max-width: 100% !important;
    min-width: 100% !important;
    box-sizing: border-box !important;
    padding: 0.75rem 0.75rem 1.5rem 0.75rem !important;
}

[data-testid="stVerticalBlock"],
[data-testid="stElementContainer"],
[data-testid="stLayoutWrapper"] {
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
    gap: 0.25rem !important;
}

/* =====================================================================
   BARRA SUPERIOR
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

div[data-testid="stElementContainer"]:has(.top-bar-marker),
div[data-testid="stElementContainer"]:has(.tab-active-marker),
div[data-testid="stElementContainer"]:has(.act-row),
div[data-testid="stElementContainer"]:has(.btn-add-marker),
div[data-testid="stElementContainer"]:has(.grid-row),
div[data-testid="stElementContainer"]:has(.qty-grid-marker),
div[data-testid="stElementContainer"]:has(.flat-item-marker) {
    display: none !important;
}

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

div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) button p,
div[data-testid="stHorizontalBlock"]:has(.top-bar-marker) div[data-testid="stPopover"] > button p {
    margin: 0 !important;
    padding: 0 !important;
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
   FILA DE ACCIONES
   ===================================================================== */
div[data-testid="stHorizontalBlock"]:has(.act-row) {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    width: 100% !important;
    margin-top: -0.15rem !important;
    margin-bottom: 0.15rem !important;
    align-items: center !important;
    justify-content: space-between !important;
}
div[data-testid="stHorizontalBlock"]:has(.act-row) > div:nth-child(1) { flex: 1.35 1 0% !important; }
div[data-testid="stHorizontalBlock"]:has(.act-row) > div:nth-child(2) { flex: 0.9 1 0% !important; display: flex; justify-content: flex-end; }
div[data-testid="stHorizontalBlock"]:has(.act-row) button { height: 2rem !important; min-height: 2rem !important; margin: 0 !important; }

div[data-testid="stColumn"]:has(.btn-add-marker) button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    color: var(--text-color, inherit) !important;
    font-size: 0.86rem !important;
    font-weight: 600 !important;
    display: inline-flex !important;
    align-items: center !important;
    gap: 5px !important;
}
div[data-testid="stColumn"]:has(.btn-add-marker) button::before {
    content: "+";
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background-color: #2D6A4F;
    color: white;
    font-weight: 700;
    font-size: 0.95rem;
}

/* =====================================================================
   MODO LISTA SIN COLUMNAS ANIDADAS (ESTRUCTURA PROPIA CON CSS GRID)
   100% ANCHO PANTALLA | 60PX ALTO | ICONO 60X60 + 10PX + NOMBRE + QTY 143X26
   ===================================================================== */
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) {
    box-sizing: border-box !important;
    display: grid !important;
    grid-template-columns: 60px 48px 47px 48px 1fr !important;
    grid-template-rows: 30px 30px !important;
    width: 100% !important;
    min-width: 100% !important;
    max-width: 100% !important;
    height: 60px !important;
    min-height: 60px !important;
    max-height: 60px !important;
    margin: 4px 0 !important;
    padding: 0 !important;
    gap: 0 !important;
    border-bottom: 1px solid rgba(130, 140, 150, 0.2) !important;
}

/* Resetear wrappers internos de las 5 celdas planas */
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div {
    width: auto !important;
    min-width: 0 !important;
    max-width: none !important;
    margin: 0 !important;
    padding: 0 !important;
    display: flex !important;
    align-items: center !important;
}
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div [data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div [data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div [data-testid="stMarkdown"],
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div [data-testid="stButton"] {
    width: 100% !important;
    height: 100% !important;
    margin: 0 !important;
    padding: 0 !important;
    gap: 0 !important;
    display: flex !important;
    align-items: center !important;
}

/* Celda 1: Icono 60x60 (ocupa las 2 filas de la columna 1) */
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(1) {
    grid-column: 1 / 2 !important;
    grid-row: 1 / 3 !important;
    width: 60px !important;
    height: 60px !important;
}
.flat-ico {
    width: 60px !important;
    height: 60px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    font-size: 2.65rem !important;
    line-height: 1 !important;
    border: none !important;
}

/* Celda 2: Nombre del producto en fila 1 a ancho completo (separado 12px del icono) */
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(2) {
    grid-column: 2 / 6 !important;
    grid-row: 1 / 2 !important;
    height: 30px !important;
    padding-left: 12px !important;
    box-sizing: border-box !important;
}
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(2) button,
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(2) button:hover,
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(2) button:focus,
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(2) button:active {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
    border-radius: 0 !important;
    width: 100% !important;
    height: 28px !important;
    min-height: 28px !important;
    padding: 0 !important;
    margin: 0 !important;
    justify-content: flex-start !important;
    text-align: left !important;
    font-weight: 700 !important;
    font-size: 1.02rem !important;
    color: var(--text-color, inherit) !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(2) button p {
    margin: 0 !important;
    padding: 0 !important;
    width: 100% !important;
    text-align: left !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    color: var(--text-color, inherit) !important;
}
.flat-name-static {
    width: 100% !important;
    font-weight: 700 !important;
    font-size: 1.02rem !important;
    line-height: 28px !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    text-align: left !important;
}

/* Celdas 3, 4, 5: Selector de cantidad en fila 2 (48 + 47 + 48 = 143px, alto 25px, separado 12px) */
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(3) {
    grid-column: 2 / 3 !important;
    grid-row: 2 / 3 !important;
    margin-left: 12px !important;
    width: 48px !important;
    height: 25px !important;
    box-sizing: border-box !important;
    border-top: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-bottom: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-left: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-right: 1px solid rgba(130, 140, 150, 0.4) !important;
    border-radius: 7px 0 0 7px !important;
    overflow: hidden !important;
}
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(4) {
    grid-column: 3 / 4 !important;
    grid-row: 2 / 3 !important;
    width: 47px !important;
    height: 25px !important;
    box-sizing: border-box !important;
    border-top: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-bottom: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    background-color: rgba(130, 140, 150, 0.14) !important;
}
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(5) {
    grid-column: 4 / 5 !important;
    grid-row: 2 / 3 !important;
    width: 48px !important;
    height: 25px !important;
    box-sizing: border-box !important;
    border-top: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-bottom: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-right: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-left: 1px solid rgba(130, 140, 150, 0.4) !important;
    border-radius: 0 7px 7px 0 !important;
    overflow: hidden !important;
}

/* Botones - y + limpios dentro de la fila 2 */
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(3) button,
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(5) button {
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    background: transparent !important;
    width: 100% !important;
    height: 22px !important;
    min-height: 22px !important;
    padding: 0 !important;
    margin: 0 !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    line-height: 1 !important;
    color: var(--text-color, inherit) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(3) button p,
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(5) button p {
    margin: 0 !important;
    padding: 0 !important;
    line-height: 1 !important;
    color: var(--text-color, inherit) !important;
}

.flat-qty-val {
    width: 100% !important;
    height: 22px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    line-height: 1 !important;
}

/* Botón + Añadir en Catálogo ocupando la fila 2 */
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(3):has(.flat-add-btn-marker) {
    grid-column: 2 / 4 !important;
    width: 110px !important;
    border: none !important;
    border-radius: 999px !important;
}
div[data-testid="stHorizontalBlock"]:has(.flat-item-marker) > div:nth-child(3):has(.flat-add-btn-marker) button {
    border: 1px solid rgba(130, 140, 150, 0.45) !important;
    border-radius: 999px !important;
    font-size: 0.82rem !important;
    height: 25px !important;
    min-height: 25px !important;
}

/* =====================================================================
   MODO CUADRÍCULA (2 COLUMNAS)
   ===================================================================== */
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

div[data-testid="stHorizontalBlock"]:has(.qty-grid-marker) {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    width: 132px !important;
    height: 26px !important;
    margin: 0 auto !important;
    border: 1.5px solid rgba(130, 140, 150, 0.65) !important;
    border-radius: 7px !important;
    overflow: hidden !important;
}
div[data-testid="stHorizontalBlock"]:has(.qty-grid-marker) > div {
    flex: 1 1 0% !important;
    padding: 0 !important;
    margin: 0 !important;
}
div[data-testid="stHorizontalBlock"]:has(.qty-grid-marker) button {
    border: none !important;
    border-radius: 0 !important;
    background: transparent !important;
    height: 23px !important;
    min-height: 23px !important;
    padding: 0 !important;
    font-weight: 700 !important;
    color: var(--text-color, inherit) !important;
}
.grid-qty-box {
    height: 23px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(130, 140, 150, 0.14);
    border-left: 1px solid rgba(130, 140, 150, 0.4);
    border-right: 1px solid rgba(130, 140, 150, 0.4);
    font-weight: 700;
    font-size: 0.88rem;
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

.stButton > button {
    border-radius: 999px !important;
    padding: 0.15rem 0.65rem !important;
    min-height: 2rem !important;
    height: 2rem !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    line-height: 1 !important;
}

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
    except Exception:
        return 1

def leer_google():
    lst = conn.read(worksheet="ListaActual", ttl=0).dropna(how="all")
    cat = conn.read(worksheet="Catalogo", ttl=0).dropna(how="all")
    if lst.empty or "producto" not in lst.columns:
        lst = pd.DataFrame(columns=COLS)
    else:
        if "nombre_lista" not in lst.columns:
            lst["nombre_lista"] = "General"
        lst["nombre_lista"] = lst["nombre_lista"].fillna("General").replace("", "General")
        lst["en_carrito"] = lst["en_carrito"].astype(bool)
        lst["cantidad"] = lst["cantidad"].apply(parse_cant)
        lst = lst.groupby(["producto", "categoria", "en_carrito", "nombre_lista"], as_index=False)["cantidad"].sum()[COLS]
    if cat.empty or "producto" not in cat.columns:
        cat = pd.DataFrame(columns=["producto", "categoria", "veces_comprado"])
    else:
        cat["veces_comprado"] = pd.to_numeric(cat["veces_comprado"], errors="coerce").fillna(1).astype(int)
    st.session_state.todas = lst
    st.session_state.cat = cat
    st.session_state.pendiente_listas = False
    st.session_state.pendiente_cat = False
    nombres = sorted(lst["nombre_lista"].unique().tolist()) or ["General"]
    st.session_state.listas = sorted(list(set(st.session_state.get("listas", []) + nombres)))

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

def sync_pendiente(forzar=False):
    ahora = time.time()
    ultimo = st.session_state.get("ultimo_guardado", 0)
    if st.session_state.get("pendiente_listas") and (forzar or (ahora - ultimo > 5)):
        conn.update(worksheet="ListaActual", data=st.session_state.todas)
        st.session_state.pendiente_listas = False
        st.session_state.ultimo_guardado = ahora
    if st.session_state.get("pendiente_cat") and (forzar or (ahora - ultimo > 5)):
        conn.update(worksheet="Catalogo", data=st.session_state.cat)
        st.session_state.pendiente_cat = False
        st.session_state.ultimo_guardado = ahora

def save_listas(df, urgente=False):
    st.session_state.todas = df
    st.session_state.pendiente_listas = True
    sync_pendiente(forzar=urgente)

def save_cat(df, urgente=False):
    st.session_state.cat = df
    st.session_state.pendiente_cat = True
    sync_pendiente(forzar=urgente)

def add_item(prod, cat, cant, l_act, urgente=False):
    pf, cf, cn = prod.strip().capitalize(), cat.strip().capitalize(), parse_cant(cant)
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
    if b1.button("Guardar", type="primary", width="stretch"):
        todas.at[idx, "producto"], todas.at[idx, "categoria"] = nn.strip().capitalize(), nc.strip().capitalize()
        save_listas(todas, urgente=True)
        st.rerun()
    if b2.button("Eliminar", width="stretch"):
        save_listas(todas.drop(index=idx).reset_index(drop=True), urgente=True)
        st.rerun()

def render_grid_qty(cant_val, key_prefix, on_minus, on_plus):
    c_m, c_q, c_p = st.columns([1, 1, 1])
    with c_m:
        st.markdown('<span class="qty-grid-marker"></span>', unsafe_allow_html=True)
        if st.button("−", key=f"{key_prefix}_m", width="stretch"):
            on_minus()
            st.rerun()
    with c_q:
        st.markdown(f'<div class="grid-qty-box">{cant_val}</div>', unsafe_allow_html=True)
    with c_p:
        if st.button("+", key=f"{key_prefix}_p", width="stretch"):
            on_plus()
            st.rerun()

def render_flat_product_row(producto, cant_val, key_prefix, on_minus, on_plus, on_edit=None, on_add_new=None):
    """Fila de producto sin columnas anidadas: 5 celdas planas colocadas con CSS Grid."""
    c1, c2, c3, c4, c5 = st.columns([1, 1, 1, 1, 1])
    with c1:
        st.markdown(f'<span class="flat-item-marker"></span><div class="flat-ico">{get_ico(producto)}</div>', unsafe_allow_html=True)
    with c2:
        if on_edit is not None:
            if st.button(producto, key=f"{key_prefix}_nm", width="stretch"):
                on_edit()
        else:
            st.markdown(f'<div class="flat-name-static">{producto}</div>', unsafe_allow_html=True)
    if cant_val > 0:
        with c3:
            if st.button("−", key=f"{key_prefix}_m", width="stretch"):
                on_minus()
                st.rerun()
        with c4:
            st.markdown(f'<div class="flat-qty-val">{cant_val}</div>', unsafe_allow_html=True)
        with c5:
            if st.button("+", key=f"{key_prefix}_p", width="stretch"):
                on_plus()
                st.rerun()
    else:
        with c3:
            st.markdown('<span class="flat-add-btn-marker"></span>', unsafe_allow_html=True)
            if st.button("+ Añadir", key=f"{key_prefix}_add", width="stretch"):
                on_add_new()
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
            nl = nn.strip().capitalize()
            st.session_state.listas = sorted(list(set(st.session_state.listas + [nl])))
            st.session_state.siguiente_lista = nl
            st.rerun()

        st.divider()
        nc = st.text_input("Duplicar actual como:", value=f"{l_act} (Copia)", key="pop_nc")
        if st.button("Duplicar lista", width="stretch", key="pop_btn_dup") and nc.strip():
            dl = nc.strip().capitalize()
            orig = todas[todas["nombre_lista"] == l_act].copy()
            if not orig.empty:
                orig["nombre_lista"], orig["en_carrito"] = dl, False
                save_listas(pd.concat([todas[todas["nombre_lista"] != dl], orig], ignore_index=True), urgente=True)
            st.session_state.listas = sorted(list(set(st.session_state.listas + [dl])))
            st.session_state.siguiente_lista = dl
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
            st.markdown(f'<div class="cat-header">{cat}</div>', unsafe_allow_html=True)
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
                                st.markdown(f'<div class="icon-card"><div class="icon-card-emoji">{get_ico(r["producto"])}</div><div class="icon-card-title">{r["producto"]}</div></div>', unsafe_allow_html=True)
                                if st.session_state.comprando:
                                    if st.button(f"Coger ({r['cantidad']})", key=f"c_{idx}", width="stretch"):
                                        todas.at[idx, "en_carrito"] = True
                                        save_listas(todas, urgente=False)
                                        st.rerun()
                                else:
                                    render_grid_qty(
                                        r["cantidad"],
                                        f"ic_{idx}",
                                        lambda i=idx: mod_cant(i, -1),
                                        lambda i=idx: mod_cant(i, 1)
                                    )
            else:
                for idx, r in ic.iterrows():
                    if st.session_state.comprando:
                        if st.checkbox(f"{get_ico(r['producto'])} **{r['producto']}** ({r['cantidad']})", key=f"k_{idx}"):
                            todas.at[idx, "en_carrito"] = True
                            save_listas(todas, urgente=False)
                            st.rerun()
                    else:
                        render_flat_product_row(
                            producto=r["producto"],
                            cant_val=r["cantidad"],
                            key_prefix=f"ls_{idx}",
                            on_minus=lambda i=idx: mod_cant(i, -1),
                            on_plus=lambda i=idx: mod_cant(i, 1),
                            on_edit=lambda i=idx, row=r: modal_edit(i, row)
                        )

        if not comp.empty:
            st.write("")
            with st.expander(f"En el carrito ({len(comp)})", expanded=st.session_state.comprando):
                for idx, r in comp.iterrows():
                    if not st.checkbox(f"{get_ico(r['producto'])} ~~{r['producto']} ({r['cantidad']})~~", value=True, key=f"u_{idx}"):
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
    st.markdown(f'<div class="carrito-badge">Añadiendo a: <b>{l_act}</b></div>', unsafe_allow_html=True)
    for cat in sorted(cat_df["categoria"].unique()):
        st.markdown(f'<div class="cat-header">{cat}</div>', unsafe_allow_html=True)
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
                            st.markdown(f'<div class="icon-card"><div class="icon-card-emoji">{get_ico(r["producto"])}</div><div class="icon-card-title">{r["producto"]}</div></div>', unsafe_allow_html=True)
                            if ca_num > 0:
                                idx_l = en_l.index[0]
                                render_grid_qty(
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
                idx_l = en_l.index[0] if ca_num > 0 else None
                render_flat_product_row(
                    producto=r["producto"],
                    cant_val=ca_num,
                    key_prefix=f"cls_{idx}",
                    on_minus=(lambda i=idx_l: mod_cant(i, -1)) if idx_l is not None else None,
                    on_plus=(lambda i=idx_l: mod_cant(i, 1)) if idx_l is not None else None,
                    on_add_new=lambda p=r["producto"], c=cat: add_item(p, c, 1, l_act, urgente=False)
                )

sync_pendiente(forzar=False)
