import time
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection
from iconos import get_ico

st.set_page_config(page_title="Lista de la compra", page_icon="📝", layout="wide", initial_sidebar_state="collapsed")

with open("style.css", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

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
