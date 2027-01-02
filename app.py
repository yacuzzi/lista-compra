import streamlit as st
import pandas as pd
import os
import re
import html
from streamlit_gsheets import GSheetsConnection

from iconos import get_ico, EMOJIS_SUGERIDOS

st.set_page_config(page_title="Mi Compra", page_icon="🛒", layout="wide", initial_sidebar_state="collapsed")

# Cargar CSS externo manteniendo una sola linea de st.markdown
css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.css")
if os.path.exists(css_path):
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

CATEGORIAS = [
    "Frutas y Verduras", "Carnicería y Pescadería", "Lácteos y Huevos",
    "Panadería y Desayuno", "Despensa", "Bebidas", "Limpieza y Hogar", "Otros"
]

CATALOGO_INICIAL = {
    "Manzanas": {"icon": "🍎", "cat": "Frutas y Verduras"},
    "Plátanos": {"icon": "🍌", "cat": "Frutas y Verduras"},
    "Tomates": {"icon": "🍅", "cat": "Frutas y Verduras"},
    "Lechuga": {"icon": "🥬", "cat": "Frutas y Verduras"},
    "Patatas": {"icon": "🥔", "cat": "Frutas y Verduras"},
    "Pechuga de pollo": {"icon": "🍗", "cat": "Carnicería y Pescadería"},
    "Salmón": {"icon": "🐟", "cat": "Carnicería y Pescadería"},
    "Carne picada": {"icon": "🥩", "cat": "Carnicería y Pescadería"},
    "Leche": {"icon": "🥛", "cat": "Lácteos y Huevos"},
    "Huevos": {"icon": "🥚", "cat": "Lácteos y Huevos"},
    "Yogures": {"icon": "🥣", "cat": "Lácteos y Huevos"},
    "Queso": {"icon": "🧀", "cat": "Lácteos y Huevos"},
    "Pan": {"icon": "🥖", "cat": "Panadería y Desayuno"},
    "Café": {"icon": "☕", "cat": "Panadería y Desayuno"},
    "Galletas": {"icon": "🍪", "cat": "Panadería y Desayuno"},
    "Arroz": {"icon": "🍚", "cat": "Despensa"},
    "Pasta": {"icon": "🍝", "cat": "Despensa"},
    "Aceite de oliva": {"icon": "🫒", "cat": "Despensa"},
    "Agua": {"icon": "💧", "cat": "Bebidas"},
    "Zumo": {"icon": "🧃", "cat": "Bebidas"},
    "Papel higiénico": {"icon": "🧻", "cat": "Limpieza y Hogar"},
    "Detergente": {"icon": "🧼", "cat": "Limpieza y Hogar"},
}

conn = st.connection("gsheets", type=GSheetsConnection)

def parse_bool(val):
    if isinstance(val, bool):
        return val
    s = str(val).strip().upper()
    return s in ("TRUE", "1", "SI", "SÍ", "YES", "VERDADERO")

def load_data():
    lists_dict = {}
    catalog_dict = {}
    need_init_save = False

    # 1. Leer pestaña Catalogo
    try:
        df_cat = conn.read(worksheet="Catalogo", ttl=0)
        if df_cat is not None and not df_cat.empty:
            df_cat = df_cat.fillna("")
            for _, row in df_cat.iterrows():
                prod = str(row.get("Producto", "")).strip()
                if prod:
                    ico = str(row.get("Icono", "")).strip() or get_ico(prod)
                    cat = str(row.get("Categoria", "")).strip() or "Otros"
                    if cat not in CATEGORIAS:
                        cat = "Otros"
                    catalog_dict[prod] = {"icon": ico, "cat": cat}
    except Exception:
        pass

    if not catalog_dict:
        catalog_dict = CATALOGO_INICIAL.copy()
        need_init_save = True

    # 2. Leer pestaña Listas
    try:
        df_lst = conn.read(worksheet="Listas", ttl=0)
        if df_lst is not None and not df_lst.empty:
            df_lst = df_lst.fillna("")
            for _, row in df_lst.iterrows():
                lname = str(row.get("Lista", "")).strip()
                prod = str(row.get("Producto", "")).strip()
                if not lname:
                    continue
                if lname not in lists_dict:
                    lists_dict[lname] = {}
                if prod:
                    try:
                        qty = int(float(row.get("Cantidad", 1)))
                        if qty < 1:
                            qty = 1
                    except Exception:
                        qty = 1
                    checked = parse_bool(row.get("Comprado", False))
                    lists_dict[lname][prod] = {"qty": qty, "checked": checked}
    except Exception:
        pass

    if not lists_dict:
        lists_dict = {
            "Supermercado": {
                "Leche": {"qty": 2, "checked": False},
                "Huevos": {"qty": 1, "checked": False},
                "Pan": {"qty": 1, "checked": False},
                "Manzanas": {"qty": 4, "checked": False},
            },
            "Frutería": {
                "Plátanos": {"qty": 6, "checked": False},
                "Tomates": {"qty": 4, "checked": False},
            }
        }
        need_init_save = True

    data_obj = {
        "active_list": list(lists_dict.keys())[0],
        "lists": lists_dict,
        "catalog": catalog_dict
    }

    if need_init_save:
        try:
            save_data_to_sheets(data_obj)
        except Exception:
            pass

    return data_obj

def save_data_to_sheets(data_obj):
    # Guardar Catalogo
    cat_rows = []
    for prod, meta in data_obj["catalog"].items():
        cat_rows.append({
            "Producto": prod,
            "Icono": meta.get("icon", "🛒"),
            "Categoria": meta.get("cat", "Otros")
        })
    df_cat = pd.DataFrame(cat_rows, columns=["Producto", "Icono", "Categoria"])
    conn.update(worksheet="Catalogo", data=df_cat)

    # Guardar Listas
    list_rows = []
    for lname, items in data_obj["lists"].items():
        if not items:
            list_rows.append({
                "Lista": lname,
                "Producto": "",
                "Cantidad": 0,
                "Comprado": False
            })
        else:
            for prod, info in items.items():
                list_rows.append({
                    "Lista": lname,
                    "Producto": prod,
                    "Cantidad": int(info.get("qty", 1)),
                    "Comprado": bool(info.get("checked", False))
                })
    df_lst = pd.DataFrame(list_rows, columns=["Lista", "Producto", "Cantidad", "Comprado"])
    conn.update(worksheet="Listas", data=df_lst)

def save_data():
    save_data_to_sheets(st.session_state.app_data)

if "app_data" not in st.session_state:
    st.session_state.app_data = load_data()
if "vista" not in st.session_state:
    st.session_state.vista = "lista"  # "lista" o "catalogo"
if "modo_compra" not in st.session_state:
    st.session_state.modo_compra = False
if "display_mode" not in st.session_state:
    st.session_state.display_mode = "lista"  # "lista" o "iconos"
if "group_by_cat" not in st.session_state:
    st.session_state.group_by_cat = False
if "show_add_panel" not in st.session_state:
    st.session_state.show_add_panel = False

data = st.session_state.app_data
active_list_name = data["active_list"]
if active_list_name not in data["lists"]:
    active_list_name = list(data["lists"].keys())[0]
    data["active_list"] = active_list_name
active_items = data["lists"][active_list_name]
catalog = data["catalog"]

# --- INTERFAZ: barra superior y navegación ---
c_tab1, c_tab2, c_edit, c_view = st.columns([1.35, 1.15, 1.35, 0.55], vertical_alignment="center")

with c_tab1:
    st.markdown('<span class="top-bar-marker"></span>', unsafe_allow_html=True)
    if st.session_state.vista == "lista":
        st.markdown('<span class="tab-active-marker"></span>', unsafe_allow_html=True)
    if st.button(f"{active_list_name}", key="nav_lista", use_container_width=True):
        st.session_state.vista = "lista"
        st.rerun()

with c_tab2:
    if st.session_state.vista == "catalogo":
        st.markdown('<span class="tab-active-marker"></span>', unsafe_allow_html=True)
    if st.button("Catálogo", key="nav_catalogo", use_container_width=True):
        st.session_state.vista = "catalogo"
        st.session_state.modo_compra = False
        st.rerun()

with c_edit:
    with st.popover("Listas", use_container_width=True):
        st.markdown("**Cambiar lista activa**")
        for lname in list(data["lists"].keys()):
            is_act = (lname == active_list_name)
            label_btn = f"✓ {lname}" if is_act else lname
            if st.button(label_btn, key=f"sel_list_{lname}", use_container_width=True):
                data["active_list"] = lname
                st.session_state.vista = "lista"
                st.rerun()

        st.divider()
        st.markdown("**Nueva lista**")
        new_lname = st.text_input("Nombre de la lista", key="new_list_input", placeholder="Ej. Mercadona", label_visibility="collapsed")
        if st.button("Crear lista", key="create_list_btn", use_container_width=True):
            clean = new_lname.strip()
            if clean and clean not in data["lists"]:
                data["lists"][clean] = {}
                data["active_list"] = clean
                st.session_state.vista = "lista"
                save_data()
                st.rerun()

        st.divider()
        st.markdown(f"**Lista actual: {active_list_name}**")
        ren_lname = st.text_input("Renombrar", value=active_list_name, key="ren_list_input", label_visibility="collapsed")
        c_r1, c_r2 = st.columns(2)
        with c_r1:
            if st.button("Renombrar", key="ren_list_btn", use_container_width=True):
                clean = ren_lname.strip()
                if clean and clean != active_list_name and clean not in data["lists"]:
                    data["lists"][clean] = data["lists"].pop(active_list_name)
                    data["active_list"] = clean
                    save_data()
                    st.rerun()
        with c_r2:
            if len(data["lists"]) > 1:
                if st.button("Eliminar", key="del_list_btn", use_container_width=True):
                    del data["lists"][active_list_name]
                    data["active_list"] = list(data["lists"].keys())[0]
                    save_data()
                    st.rerun()

        st.divider()
        if st.button("Recargar de Drive", key="reload_drive_btn", use_container_width=True):
            st.session_state.app_data = load_data()
            st.rerun()

        if st.session_state.vista == "lista" and any(v.get("checked") for v in active_items.values()):
            if st.button("Vaciar comprados", key="clear_checked", use_container_width=True):
                data["lists"][active_list_name] = {k: v for k, v in active_items.items() if not v.get("checked")}
                save_data()
                st.rerun()

with c_view:
    view_icon = ":material/format_list_bulleted:" if st.session_state.display_mode == "iconos" else ":material/grid_view:"
    view_help = "Cambiar a vista lista" if st.session_state.display_mode == "iconos" else "Cambiar a vista cuadrícula"
    if st.button("", icon=view_icon, key="btn_toggle_view", help=view_help, use_container_width=True):
        st.session_state.display_mode = "lista" if st.session_state.display_mode == "iconos" else "iconos"
        st.rerun()

# --- FILA DE ACCIONES ---
if st.session_state.vista == "lista":
    c_act1, c_act2, c_act3 = st.columns([1.8, 0.35, 0.35], vertical_alignment="center")
    with c_act1:
        st.markdown('<span class="act-row"></span><span class="btn-add-marker"></span>', unsafe_allow_html=True)
        if st.button("Añadir productos", key="btn_toggle_add"):
            st.session_state.show_add_panel = not st.session_state.show_add_panel
            st.rerun()
    with c_act2:
        shop_type = "primary" if st.session_state.modo_compra else "secondary"
        if st.button("", icon=":material/shopping_cart:", key="btn_modo_compra", type=shop_type, help="Modo comprando"):
            st.session_state.modo_compra = not st.session_state.modo_compra
            st.rerun()
    with c_act3:
        cat_type = "primary" if st.session_state.group_by_cat else "secondary"
        if st.button("", icon=":material/folder:", key="btn_group_cat", type=cat_type, help="Agrupar por categorías"):
            st.session_state.group_by_cat = not st.session_state.group_by_cat
            st.rerun()
else:
    c_act1, c_act2, c_act3 = st.columns([1.8, 0.35, 0.35], vertical_alignment="center")
    with c_act1:
        st.markdown('<span class="act-row"></span><span class="btn-add-marker"></span>', unsafe_allow_html=True)
        if st.button("Nuevo en catálogo", key="btn_toggle_add_cat"):
            st.session_state.show_add_panel = not st.session_state.show_add_panel
            st.rerun()
    with c_act2:
        st.empty()
    with c_act3:
        cat_type = "primary" if st.session_state.group_by_cat else "secondary"
        if st.button("", icon=":material/folder:", key="btn_group_cat_catalog", type=cat_type, help="Agrupar por categorías"):
            st.session_state.group_by_cat = not st.session_state.group_by_cat
            st.rerun()

# --- FORMULARIO: alta de productos ---
if st.session_state.show_add_panel:
    with st.container(border=True):
        c_in1, c_in2 = st.columns([2, 1])
        with c_in1:
            prod_input = st.text_input("Producto", placeholder="Ej. Aguacates", key="add_prod_name", label_visibility="collapsed")
        with c_in2:
            if st.session_state.vista == "lista":
                prod_qty = st.number_input("Cant.", min_value=1, value=1, step=1, key="add_prod_qty", label_visibility="collapsed")
            else:
                prod_qty = 1

        c_cat, c_ico = st.columns([1.4, 1])
        with c_cat:
            default_cat = "Otros"
            if prod_input.strip():
                for cname, cinfo in catalog.items():
                    if cname.lower() == prod_input.strip().lower():
                        default_cat = cinfo["cat"]
                        break
            cat_sel = st.selectbox("Categoría", CATEGORIAS, index=CATEGORIAS.index(default_cat), key="add_prod_cat", label_visibility="collapsed")
        with c_ico:
            suggested = get_ico(prod_input) if prod_input.strip() else "🛒"
            if prod_input.strip():
                for cname, cinfo in catalog.items():
                    if cname.lower() == prod_input.strip().lower():
                        suggested = cinfo["icon"]
                        break
            emoji_list = [suggested] + [e for e in EMOJIS_SUGERIDOS if e != suggested]
            ico_sel = st.selectbox("Icono", emoji_list, key="add_prod_ico", label_visibility="collapsed")

        c_b1, c_b2 = st.columns(2)
        with c_b1:
            if st.button("Guardar", type="primary", use_container_width=True, key="save_new_prod"):
                clean_p = prod_input.strip()
                if clean_p:
                    matched_name = clean_p
                    for cname in catalog.keys():
                        if cname.lower() == clean_p.lower():
                            matched_name = cname
                            break
                    if matched_name not in catalog:
                        catalog[matched_name] = {"icon": ico_sel, "cat": cat_sel}
                    else:
                        catalog[matched_name]["icon"] = ico_sel
                        catalog[matched_name]["cat"] = cat_sel

                    if st.session_state.vista == "lista":
                        if matched_name in active_items:
                            active_items[matched_name]["qty"] += int(prod_qty)
                            active_items[matched_name]["checked"] = False
                        else:
                            active_items[matched_name] = {"qty": int(prod_qty), "checked": False}
                    save_data()
                    st.session_state.show_add_panel = False
                    st.rerun()
        with c_b2:
            if st.button("Cancelar", use_container_width=True, key="cancel_new_prod"):
                st.session_state.show_add_panel = False
                st.rerun()

def slugify(text):
    return re.sub(r'[^a-zA-Z0-9]', '_', text)

# --- VISTA LISTA: filas de productos ---
def render_product_list_mode(items_dict, is_catalog=False):
    for name, info in items_dict.items():
        skey = slugify(name)
        meta = catalog.get(name, {"icon": "🛒", "cat": "Otros"})
        icon = html.escape(str(meta.get("icon", get_ico(name))))
        checked = info.get("checked", False) if not is_catalog else False
        qty = info.get("qty", 1) if not is_catalog else active_items.get(name, {}).get("qty", 0)

        # 5 celdas planas para cuadrícula CSS directa (sin columnas anidadas)
        c1, c2, c3, c4, c5 = st.columns([1, 3, 1, 1, 1], vertical_alignment="center")

        with c1:
            st.markdown(f'<span class="flat-item-marker"></span><div class="flat-ico">{icon}</div>', unsafe_allow_html=True)

        with c2:
            if not is_catalog and st.session_state.modo_compra:
                if st.button(name, key=f"chk_{skey}", use_container_width=True):
                    active_items[name]["checked"] = not checked
                    save_data()
                    st.rerun()
            else:
                st.markdown(f'<div class="flat-name-static">{html.escape(str(name))}</div>', unsafe_allow_html=True)

        with c3:
            if st.button("−", key=f"dec_{'cat' if is_catalog else 'lst'}_{skey}"):
                if is_catalog:
                    if name in active_items:
                        if active_items[name]["qty"] > 1:
                            active_items[name]["qty"] -= 1
                        else:
                            del active_items[name]
                        save_data()
                        st.rerun()
                else:
                    if qty > 1:
                        active_items[name]["qty"] -= 1
                    else:
                        del active_items[name]
                    save_data()
                    st.rerun()

        with c4:
            st.markdown(f'<div class="flat-qty-val">{qty}</div>', unsafe_allow_html=True)

        with c5:
            if st.button("+", key=f"inc_{'cat' if is_catalog else 'lst'}_{skey}"):
                if is_catalog:
                    if name in active_items:
                        active_items[name]["qty"] += 1
                    else:
                        active_items[name] = {"qty": 1, "checked": False}
                else:
                    active_items[name]["qty"] += 1
                save_data()
                st.rerun()

# --- VISTA CUADRÍCULA: rejilla fluida de columnas fijas de 106 x 166 px ---
def render_product_grid_mode(items_dict, is_catalog=False):
    names = list(items_dict.keys())
    if not names:
        return

    with st.container():
        st.markdown('<span class="icon-grid-wrap-marker"></span>', unsafe_allow_html=True)
        for name in names:
            skey = slugify(name)
            info = items_dict[name]
            meta = catalog.get(name, {"icon": "🛒", "cat": "Otros"})
            icon = html.escape(str(meta.get("icon", get_ico(name))))
            checked = info.get("checked", False) if not is_catalog else False
            qty = info.get("qty", 1) if not is_catalog else active_items.get(name, {}).get("qty", 0)
            card_class = "icon-card checked" if checked else "icon-card"

            with st.container(border=True):
                st.markdown(
                    f'<div class="{card_class}">'
                    f'<div class="icon-card-emoji">{icon}</div>'
                    f'<div class="icon-card-title">{html.escape(str(name))}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
                if not is_catalog and st.session_state.modo_compra:
                    lbl = "En carrito ✓" if checked else "Marcar"
                    if st.button(lbl, key=f"gchk_{skey}", use_container_width=True):
                        active_items[name]["checked"] = not checked
                        save_data()
                        st.rerun()
                else:
                    with st.container():
                        st.markdown('<span class="grid-qty-row-marker"></span>', unsafe_allow_html=True)
                        if st.button("−", key=f"gdec_{'cat' if is_catalog else 'lst'}_{skey}"):
                            if is_catalog:
                                if name in active_items:
                                    if active_items[name]["qty"] > 1:
                                        active_items[name]["qty"] -= 1
                                    else:
                                        del active_items[name]
                                    save_data()
                                    st.rerun()
                            else:
                                if qty > 1:
                                    active_items[name]["qty"] -= 1
                                else:
                                    del active_items[name]
                                save_data()
                                st.rerun()
                        st.markdown(f'<div class="grid-qty-box">{qty}</div>', unsafe_allow_html=True)
                        if st.button("+", key=f"ginc_{'cat' if is_catalog else 'lst'}_{skey}"):
                            if is_catalog:
                                if name in active_items:
                                    active_items[name]["qty"] += 1
                                else:
                                    active_items[name] = {"qty": 1, "checked": False}
                            else:
                                active_items[name]["qty"] += 1
                            save_data()
                            st.rerun()

# --- DISTRIBUCIÓN: categorías y modo de visualización ---
def render_items(items_dict, is_catalog=False):
    if not items_dict:
        st.info("No hay productos aquí todavía.")
        return

    if st.session_state.group_by_cat:
        grouped = {c: {} for c in CATEGORIAS}
        for name, info in items_dict.items():
            cat = catalog.get(name, {}).get("cat", "Otros")
            if cat not in grouped:
                grouped[cat] = {}
            grouped[cat][name] = info

        for cat in CATEGORIAS:
            if grouped[cat]:
                st.markdown(f'<div class="cat-header">{cat}</div>', unsafe_allow_html=True)
                if st.session_state.display_mode == "lista":
                    render_product_list_mode(grouped[cat], is_catalog=is_catalog)
                else:
                    render_product_grid_mode(grouped[cat], is_catalog=is_catalog)
    else:
        if st.session_state.display_mode == "lista":
            render_product_list_mode(items_dict, is_catalog=is_catalog)
        else:
            render_product_grid_mode(items_dict, is_catalog=is_catalog)

# --- PANTALLA PRINCIPAL ---
if st.session_state.vista == "lista":
    pendientes = {k: v for k, v in active_items.items() if not v.get("checked")}
    comprados = {k: v for k, v in active_items.items() if v.get("checked")}

    if not active_items:
        st.info(f"La lista «{active_list_name}» está vacía. Pulsa en «Añadir productos» o ve a «Catálogo».")
    else:
        render_items(pendientes, is_catalog=False)
        if comprados:
            st.markdown(f'<div class="carrito-badge">En el carrito ({len(comprados)})</div>', unsafe_allow_html=True)
            render_items(comprados, is_catalog=False)
else:
    render_items(catalog, is_catalog=True)
