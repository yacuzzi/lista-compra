import time
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="Lista de la compra", page_icon="📝", layout="centered")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Quicksand', sans-serif; }
.titulo-app { font-family: 'Quicksand', sans-serif; font-weight: 700; font-size: 2rem; color: #1B4332; margin-bottom: 0; line-height: 1.2; }
.subtitulo-lista { font-size: 0.95rem; font-weight: 600; color: #52796F; margin-bottom: 10px; }
.cat-header { font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: #6C757D; margin-top: 16px; margin-bottom: 6px; border-bottom: 1px solid #E9ECEF; padding-bottom: 2px; }
.stButton > button { border-radius: 999px !important; padding: 0.2rem 0.75rem !important; min-height: 2rem !important; height: 2rem !important; font-size: 0.85rem !important; font-weight: 600 !important; line-height: 1 !important; }
div[data-testid="stColumn"]:has(.btn-add-marker) button { background: transparent !important; border: none !important; box-shadow: none !important; padding-left: 0 !important; color: #1B4332 !important; font-size: 0.95rem !important; display: inline-flex !important; align-items: center !important; gap: 8px !important; }
div[data-testid="stColumn"]:has(.btn-add-marker) button::before { content: "+"; display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; border-radius: 50%; background-color: #2D6A4F; color: white; font-weight: 700; font-size: 1rem; }
.icon-card { background: #F8F9FA; border: 1px solid #E9ECEF; border-radius: 14px; padding: 10px 6px; text-align: center; margin-bottom: 6px; }
.icon-card-emoji { font-size: 2rem; line-height: 1.2; }
.icon-card-title { font-weight: 700; font-size: 0.85rem; margin-top: 4px; color: #212529; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.icon-card-qty { font-size: 0.8rem; font-weight: 700; color: #2D6A4F; }
.carrito-badge { text-align: right; font-size: 0.85rem; font-weight: 600; color: #495057; padding-top: 6px; }
#MainMenu {visibility: hidden !important;}
.stAppDeployButton {display: none !important;}
footer {visibility: hidden !important;}
[data-testid="stHeaderActionElements"] {display: none !important;}
</style>""", unsafe_allow_html=True)

conn = st.connection("gsheets", type=GSheetsConnection)
COLS = ["producto", "categoria", "cantidad", "en_carrito", "nombre_lista"]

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

def get_ico(p):
    pl = str(p).lower()
    for k, v in ICONOS.items():
        if k in pl:
            return v
    return "🛒"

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
if "iconos" not in st.session_state:
    st.session_state.iconos = False

# Aplicar cambio de lista pendiente ANTES de crear el widget selectbox
if "siguiente_lista" in st.session_state:
    st.session_state.sel_l = st.session_state.pop("siguiente_lista")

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

todas, cat_df = st.session_state.todas, st.session_state.cat

with st.sidebar:
    st.markdown("### Mis Listas")
    l_act = st.selectbox("Lista activa:", st.session_state.listas, key="sel_l")
    with st.expander("Nueva lista o Duplicar"):
        nn = st.text_input("Crear vacía:", placeholder="Ej. Mercadona")
        if st.button("Crear", type="primary", width="stretch") and nn.strip():
            nl = nn.strip().capitalize()
            st.session_state.listas = sorted(list(set(st.session_state.listas + [nl])))
            st.session_state.siguiente_lista = nl
            st.rerun()
        st.divider()
        lo = st.selectbox("Duplicar de:", st.session_state.listas, index=st.session_state.listas.index(l_act))
        nc = st.text_input("Nombre copia:", value=f"{lo} (Copia)")
        if st.button("Duplicar", width="stretch") and nc.strip():
            dl = nc.strip().capitalize()
            orig = todas[todas["nombre_lista"] == lo].copy()
            if not orig.empty:
                orig["nombre_lista"], orig["en_carrito"] = dl, False
                save_listas(pd.concat([todas[todas["nombre_lista"] != dl], orig], ignore_index=True), urgente=True)
            st.session_state.listas = sorted(list(set(st.session_state.listas + [dl])))
            st.session_state.siguiente_lista = dl
            st.rerun()
    st.divider()
    if st.button("Cargar Top 15 habituales", width="stretch") and not cat_df.empty:
        top = cat_df.sort_values(by=["veces_comprado", "producto"], ascending=[False, True]).head(15)
        df_tmp = st.session_state.todas.copy()
        for _, r in top.iterrows():
            pf, cf = r["producto"], r["categoria"]
            m = (df_tmp["nombre_lista"] == l_act) & (df_tmp["producto"].str.lower() == pf.lower())
            if not m.any():
                df_tmp = pd.concat([df_tmp, pd.DataFrame([{"producto": pf, "categoria": cf, "cantidad": 1, "en_carrito": False, "nombre_lista": l_act}])], ignore_index=True)
        save_listas(df_tmp, urgente=True)
        st.rerun()
    if st.button(f"Vaciar '{l_act}'", width="stretch"):
        save_listas(todas[todas["nombre_lista"] != l_act].reset_index(drop=True), urgente=True)
        st.rerun()
    if len(st.session_state.listas) > 1 and st.button(f"Eliminar '{l_act}'", width="stretch"):
        save_listas(todas[todas["nombre_lista"] != l_act].reset_index(drop=True), urgente=True)
        st.session_state.listas.remove(l_act)
        st.session_state.siguiente_lista = st.session_state.listas[0]
        st.rerun()
    st.divider()
    if st.button("Guardar y Sincronizar Drive", width="stretch"):
        sync_pendiente(forzar=True)
        leer_google()
        st.toast("Todo guardado y sincronizado")
        st.rerun()

@st.dialog("Añadir a la lista")
def modal_add():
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

st.markdown('<div class="titulo-app">Lista de la compra</div>', unsafe_allow_html=True)
st.markdown(f'<div class="subtitulo-lista">Lista: {l_act}</div>', unsafe_allow_html=True)

ldf = todas[todas["nombre_lista"] == l_act].copy()
pend = ldf[~ldf["en_carrito"]] if not ldf.empty else pd.DataFrame()
comp = ldf[ldf["en_carrito"]] if not ldf.empty else pd.DataFrame()

ca, cc = st.columns([1.5, 2])
with ca:
    st.markdown('<span class="btn-add-marker"></span>', unsafe_allow_html=True)
    if st.button("Añadir", key="b_add"):
        modal_add()
with cc:
    estado_sync = " · Pendiente guardar" if st.session_state.get("pendiente_listas") else ""
    st.markdown(f'<div class="carrito-badge">En carrito: {len(comp)} / {len(ldf)}{estado_sync}</div>', unsafe_allow_html=True)

p1, p2, p3 = st.columns([1.4, 1, 1])
if p1.button("Comprando", type="primary" if st.session_state.comprando else "secondary", width="stretch"):
    st.session_state.comprando = not st.session_state.comprando
    st.rerun()
if p2.button("Iconos", type="primary" if st.session_state.iconos else "secondary", width="stretch"):
    st.session_state.iconos = True
    st.rerun()
if p3.button("Lista", type="primary" if not st.session_state.iconos else "secondary", width="stretch"):
    st.session_state.iconos = False
    st.rerun()

tab1, tab2 = st.tabs([l_act, "Catálogo"])
with tab1:
    if ldf.empty:
        st.info("Lista vacía. Pulsa + Añadir arriba.")
    else:
        for cat in sorted(pend["categoria"].unique()):
            st.markdown(f'<div class="cat-header">{cat}</div>', unsafe_allow_html=True)
            ic = pend[pend["categoria"] == cat].sort_values(by="producto")
            if st.session_state.iconos:
                cols = st.columns(3)
                for i, (idx, r) in enumerate(ic.iterrows()):
                    with cols[i % 3]:
                        st.markdown(f'<div class="icon-card"><div class="icon-card-emoji">{get_ico(r["producto"])}</div><div class="icon-card-title">{r["producto"]}</div><div class="icon-card-qty">x{r["cantidad"]}</div></div>', unsafe_allow_html=True)
                        if st.session_state.comprando:
                            if st.button("Coger", key=f"c_{idx}", width="stretch"):
                                todas.at[idx, "en_carrito"] = True
                                save_listas(todas, urgente=False)
                                st.rerun()
                        else:
                            bm, bp = st.columns(2)
                            if bm.button("-", key=f"im_{idx}", width="stretch"):
                                mod_cant(idx, -1)
                                st.rerun()
                            if bp.button("+", key=f"ip_{idx}", width="stretch"):
                                mod_cant(idx, 1)
                                st.rerun()
            else:
                for idx, r in ic.iterrows():
                    if st.session_state.comprando:
                        if st.checkbox(f"{get_ico(r['producto'])} **{r['producto']}** ({r['cantidad']})", key=f"k_{idx}"):
                            todas.at[idx, "en_carrito"] = True
                            save_listas(todas, urgente=False)
                            st.rerun()
                    else:
                        ct, cm, cq, cp = st.columns([4, 1, 0.8, 1])
                        if ct.button(f"{get_ico(r['producto'])} {r['producto']}", key=f"et_{idx}", width="stretch"):
                            modal_edit(idx, r)
                        if cm.button("-", key=f"lm_{idx}", width="stretch"):
                            mod_cant(idx, -1)
                            st.rerun()
                        cq.markdown(f"<div style='text-align:center;font-weight:700;padding-top:5px'>{r['cantidad']}</div>", unsafe_allow_html=True)
                        if cp.button("+", key=f"lp_{idx}", width="stretch"):
                            mod_cant(idx, 1)
                            st.rerun()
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

with tab2:
    for cat in sorted(cat_df["categoria"].unique()):
        st.markdown(f'<div class="cat-header">{cat}</div>', unsafe_allow_html=True)
        ic = cat_df[cat_df["categoria"] == cat].sort_values(by=["veces_comprado", "producto"], ascending=[False, True])
        if st.session_state.iconos:
            cols = st.columns(3)
            for i, (idx, r) in enumerate(ic.iterrows()):
                en_l = ldf[ldf["producto"].str.lower() == r["producto"].lower()]
                ca_num = int(en_l["cantidad"].iloc[0]) if not en_l.empty else 0
                with cols[i % 3]:
                    st.markdown(f'<div class="icon-card"><div class="icon-card-emoji">{get_ico(r["producto"])}</div><div class="icon-card-title">{r["producto"]}</div><div class="icon-card-qty">En lista: {ca_num}</div></div>', unsafe_allow_html=True)
                    if st.button("+ Añadir", key=f"cia_{idx}", width="stretch"):
                        add_item(r["producto"], cat, 1, l_act, urgente=False)
                        st.rerun()
        else:
            for idx, r in ic.iterrows():
                en_l = ldf[ldf["producto"].str.lower() == r["producto"].lower()]
                ca_num = int(en_l["cantidad"].iloc[0]) if not en_l.empty else 0
                ci, cm, cq, cp = st.columns([4, 1, 0.8, 1])
                ci.markdown(f"{get_ico(r['producto'])} **{r['producto']}**")
                if ca_num > 0:
                    if cm.button("-", key=f"cm_{idx}", width="stretch"):
                        mod_cant(en_l.index[0], -1)
                        st.rerun()
                    cq.markdown(f"<div style='text-align:center;font-weight:700;padding-top:5px'>{ca_num}</div>", unsafe_allow_html=True)
                    if cp.button("+", key=f"cp_{idx}", width="stretch"):
                        mod_cant(en_l.index[0], 1)
                        st.rerun()
                else:
                    if cp.button("+", key=f"ca_{idx}", width="stretch"):
                        add_item(r["producto"], cat, 1, l_act, urgente=False)
                        st.rerun()

sync_pendiente(forzar=False)
