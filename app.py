import streamlit as st
import pandas as pd
import os
import re
import html
import hashlib
import uuid
from datetime import datetime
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

def hash_pass(pwd):
    return hashlib.sha256(str(pwd).strip().encode("utf-8")).hexdigest()

def parse_bool(val):
    if isinstance(val, bool):
        return val
    s = str(val).strip().upper()
    return s in ("TRUE", "1", "SI", "SÍ", "YES", "VERDADERO")

def slugify(text):
    return re.sub(r'[^a-zA-Z0-9]', '_', str(text))

def safe_write_worksheet(worksheet_name, df):
    """Actualiza una pestaña o la crea automáticamente si no existe en Google Sheets."""
    try:
        conn.update(worksheet=worksheet_name, data=df)
    except Exception as e:
        if "WorksheetNotFound" in type(e).__name__ or "WorksheetNotFound" in str(e):
            conn.create(worksheet=worksheet_name, data=df)
        else:
            raise e

# --- AUTO-MIGRACIÓN Y CARGA DE DATOS ---
def ensure_structure_and_load():
    # 1. Leer o inicializar Usuarios
    users_dict = {}
    need_users_save = False
    try:
        df_u = conn.read(worksheet="Usuarios", ttl=0)
        if df_u is not None and not df_u.empty:
            df_u = df_u.fillna("")
            for _, row in df_u.iterrows():
                u = str(row.get("Usuario", "")).strip().lower()
                if u:
                    users_dict[u] = {
                        "password_hash": str(row.get("Password_Hash", "")).strip(),
                        "ultima_vista": str(row.get("Ultima_Vista", "iconos")).strip() or "iconos",
                        "agrupar_cat": parse_bool(row.get("Agrupar_Cat", False)),
                        "ultima_lista_id": str(row.get("Ultima_Lista_ID", "")).strip()
                    }
    except Exception:
        need_users_save = True

    if not users_dict:
        users_dict["admin"] = {
            "password_hash": hash_pass("1234"),
            "ultima_vista": "iconos",
            "agrupar_cat": False,
            "ultima_lista_id": "L001"
        }
        need_users_save = True

    if need_users_save:
        save_users_to_sheets(users_dict)

    # 2. Leer o inicializar Catalogo
    catalog_dict = {}
    need_cat_save = False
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
        need_cat_save = True

    # 3. Leer y auto-migrar Listas
    lists_dict = {}
    need_lists_save = False
    try:
        df_lst = conn.read(worksheet="Listas", ttl=0)
        if df_lst is not None and not df_lst.empty:
            df_lst = df_lst.fillna("")
            cols = [c.strip() for c in df_lst.columns]

            # Detectar si tiene el formato antiguo (sin Lista_ID) y migrar manteniendo datos
            if "Lista_ID" not in cols and "Lista" in cols:
                name_to_id = {}
                counter = 1
                for _, row in df_lst.iterrows():
                    lname = str(row.get("Lista", "")).strip()
                    prod = str(row.get("Producto", "")).strip()
                    if not lname:
                        continue
                    if lname not in name_to_id:
                        lid = f"L{counter:03d}"
                        name_to_id[lname] = lid
                        lists_dict[lid] = {
                            "name": lname,
                            "owner": "admin",
                            "shared_with": [],
                            "items": {}
                        }
                        counter += 1
                    lid = name_to_id[lname]
                    if prod:
                        try:
                            qty = max(1, int(float(row.get("Cantidad", 1))))
                        except Exception:
                            qty = 1
                        checked = parse_bool(row.get("Comprado", False))
                        lists_dict[lid]["items"][prod] = {"qty": qty, "checked": checked}
                need_lists_save = True
            else:
                # Formato nuevo
                for _, row in df_lst.iterrows():
                    lid = str(row.get("Lista_ID", "")).strip()
                    lname = str(row.get("Nombre_Lista", "")).strip()
                    owner = str(row.get("Propietario", "admin")).strip().lower() or "admin"
                    shared_raw = str(row.get("Compartido_Con", "")).strip()
                    shared_list = [x.strip().lower() for x in shared_raw.split(",") if x.strip()]
                    prod = str(row.get("Producto", "")).strip()

                    if not lid or not lname:
                        continue
                    if lid not in lists_dict:
                        lists_dict[lid] = {
                            "name": lname,
                            "owner": owner,
                            "shared_with": shared_list,
                            "items": {}
                        }
                    if prod:
                        try:
                            qty = max(1, int(float(row.get("Cantidad", 1))))
                        except Exception:
                            qty = 1
                        checked = parse_bool(row.get("Comprado", False))
                        lists_dict[lid]["items"][prod] = {"qty": qty, "checked": checked}
    except Exception:
        pass

    if not lists_dict:
        lists_dict = {
            "L001": {
                "name": "Supermercado",
                "owner": "admin",
                "shared_with": [],
                "items": {
                    "Leche": {"qty": 2, "checked": False},
                    "Huevos": {"qty": 1, "checked": False},
                    "Pan": {"qty": 1, "checked": False},
                    "Manzanas": {"qty": 4, "checked": False},
                }
            }
        }
        need_lists_save = True

    # 4. Leer o inicializar Historial
    history_rows = []
    need_hist_save = False
    try:
        df_h = conn.read(worksheet="Historial", ttl=0)
        if df_h is not None and not df_h.empty:
            df_h = df_h.fillna("")
            history_rows = df_h.to_dict("records")
        elif df_h is None or len(df_h.columns) == 0:
            need_hist_save = True
    except Exception:
        need_hist_save = True

    if need_hist_save:
        df_h_init = pd.DataFrame(columns=["Compra_ID", "Fecha_Compra", "Usuario", "Lista_Origen", "Producto", "Cantidad"])
        try:
            safe_write_worksheet("Historial", df_h_init)
        except Exception:
            pass

    data_obj = {
        "users": users_dict,
        "lists": lists_dict,
        "catalog": catalog_dict,
        "history": history_rows
    }

    if need_cat_save or need_lists_save:
        save_all_to_sheets(data_obj, save_users=False)

    return data_obj

def save_users_to_sheets(users_dict):
    rows = []
    for u, info in users_dict.items():
        rows.append({
            "Usuario": u,
            "Password_Hash": info.get("password_hash", ""),
            "Ultima_Vista": info.get("ultima_vista", "iconos"),
            "Agrupar_Cat": bool(info.get("agrupar_cat", False)),
            "Ultima_Lista_ID": info.get("ultima_lista_id", "")
        })
    df_u = pd.DataFrame(rows, columns=["Usuario", "Password_Hash", "Ultima_Vista", "Agrupar_Cat", "Ultima_Lista_ID"])
    safe_write_worksheet("Usuarios", df_u)

def save_all_to_sheets(data_obj, save_users=True):
    if save_users:
        save_users_to_sheets(data_obj["users"])

    # Catalogo
    cat_rows = []
    for prod, meta in data_obj["catalog"].items():
        cat_rows.append({
            "Producto": prod,
            "Icono": meta.get("icon", "🛒"),
            "Categoria": meta.get("cat", "Otros")
        })
    df_cat = pd.DataFrame(cat_rows, columns=["Producto", "Icono", "Categoria"])
    safe_write_worksheet("Catalogo", df_cat)

    # Listas
    list_rows = []
    for lid, linfo in data_obj["lists"].items():
        shared_str = ",".join(linfo.get("shared_with", []))
        items = linfo.get("items", {})
        if not items:
            list_rows.append({
                "Lista_ID": lid,
                "Nombre_Lista": linfo["name"],
                "Propietario": linfo["owner"],
                "Compartido_Con": shared_str,
                "Producto": "",
                "Cantidad": 0,
                "Comprado": False
            })
        else:
            for prod, info in items.items():
                list_rows.append({
                    "Lista_ID": lid,
                    "Nombre_Lista": linfo["name"],
                    "Propietario": linfo["owner"],
                    "Compartido_Con": shared_str,
                    "Producto": prod,
                    "Cantidad": int(info.get("qty", 1)),
                    "Comprado": bool(info.get("checked", False))
                })
    df_lst = pd.DataFrame(list_rows, columns=["Lista_ID", "Nombre_Lista", "Propietario", "Compartido_Con", "Producto", "Cantidad", "Comprado"])
    safe_write_worksheet("Listas", df_lst)

def save_history_to_sheets(history_rows):
    df_h = pd.DataFrame(history_rows, columns=["Compra_ID", "Fecha_Compra", "Usuario", "Lista_Origen", "Producto", "Cantidad"])
    safe_write_worksheet("Historial", df_h)

def save_data(include_users=False):
    save_all_to_sheets(st.session_state.app_data, save_users=include_users)

# --- INICIALIZACIÓN DE ESTADO ---
if "app_data" not in st.session_state:
    st.session_state.app_data = ensure_structure_and_load()
if "current_user" not in st.session_state:
    st.session_state.current_user = None
if "vista" not in st.session_state:
    st.session_state.vista = "lista"
if "modo_compra" not in st.session_state:
    st.session_state.modo_compra = False
if "display_mode" not in st.session_state:
    st.session_state.display_mode = "iconos"  # Cuadrícula por defecto
if "group_by_cat" not in st.session_state:
    st.session_state.group_by_cat = False
if "show_add_panel" not in st.session_state:
    st.session_state.show_add_panel = False

data = st.session_state.app_data

# --- PANTALLA DE LOGIN / REGISTRO ---
if not st.session_state.current_user:
    st.markdown("## 🛒 Mi Compra")
    tab_login, tab_reg = st.tabs(["Iniciar sesión", "Crear cuenta"])

    with tab_login:
        u_in = st.text_input("Usuario", key="login_user").strip().lower()
        p_in = st.text_input("Contraseña", type="password", key="login_pass")
        if st.button("Entrar", type="primary", use_container_width=True):
            users = data["users"]
            if u_in in users and users[u_in]["password_hash"] == hash_pass(p_in):
                st.session_state.current_user = u_in
                st.session_state.display_mode = users[u_in].get("ultima_vista", "iconos")
                st.session_state.group_by_cat = users[u_in].get("agrupar_cat", False)
                st.session_state.active_list_id = users[u_in].get("ultima_lista_id", "")
                st.rerun()
            else:
                st.error("Usuario o contraseña incorrectos.")

    with tab_reg:
        new_u = st.text_input("Nuevo usuario (sin espacios)", key="reg_user").strip().lower()
        new_p = st.text_input("Contraseña", type="password", key="reg_pass")
        if st.button("Registrarme", type="primary", use_container_width=True):
            if not new_u or " " in new_u or len(new_p) < 3:
                st.warning("Usa un usuario sin espacios y una contraseña de al menos 3 caracteres.")
            elif new_u in data["users"]:
                st.error("Ese nombre de usuario ya existe.")
            else:
                new_lid = f"L_{uuid.uuid4().hex[:6]}"
                data["users"][new_u] = {
                    "password_hash": hash_pass(new_p),
                    "ultima_vista": "iconos",
                    "agrupar_cat": False,
                    "ultima_lista_id": new_lid
                }
                data["lists"][new_lid] = {
                    "name": "Mi Lista",
                    "owner": new_u,
                    "shared_with": [],
                    "items": {}
                }
                save_data(include_users=True)
                st.session_state.current_user = new_u
                st.session_state.display_mode = "iconos"
                st.session_state.group_by_cat = False
                st.session_state.active_list_id = new_lid
                st.rerun()
    st.stop()

# --- FILTRAR LISTAS ACCESIBLES PARA EL USUARIO ---
current_user = st.session_state.current_user
user_lists = {
    lid: linfo for lid, linfo in data["lists"].items()
    if linfo["owner"] == current_user or current_user in linfo.get("shared_with", [])
}

if not user_lists:
    new_lid = f"L_{uuid.uuid4().hex[:6]}"
    data["lists"][new_lid] = {
        "name": "Mi Lista",
        "owner": current_user,
        "shared_with": [],
        "items": {}
    }
    save_data()
    user_lists = {new_lid: data["lists"][new_lid]}

active_lid = st.session_state.get("active_list_id", "")
if active_lid not in user_lists:
    active_lid = list(user_lists.keys())[0]
    st.session_state.active_list_id = active_lid

active_list_obj = data["lists"][active_lid]
active_list_name = active_list_obj["name"]
active_items = active_list_obj["items"]
catalog = data["catalog"]
is_owner = (active_list_obj["owner"] == current_user)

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
        st.caption(f"Sesión: **{current_user}**")
        st.markdown("**Mis listas y compartidas**")
        for lid, linfo in user_lists.items():
            is_act = (lid == active_lid)
            tag_shared = f" (de {linfo['owner']})" if linfo["owner"] != current_user else ""
            label_btn = f"✓ {linfo['name']}{tag_shared}" if is_act else f"{linfo['name']}{tag_shared}"
            if st.button(label_btn, key=f"sel_list_{lid}", use_container_width=True):
                st.session_state.active_list_id = lid
                data["users"][current_user]["ultima_lista_id"] = lid
                save_users_to_sheets(data["users"])
                st.session_state.vista = "lista"
                st.rerun()

        st.divider()
        st.markdown("**Nueva lista**")
        new_lname = st.text_input("Nombre", key="new_list_input", placeholder="Ej. Mercadona", label_visibility="collapsed")
        if st.button("Crear lista", key="create_list_btn", use_container_width=True):
            clean = new_lname.strip()
            if clean:
                new_lid = f"L_{uuid.uuid4().hex[:6]}"
                data["lists"][new_lid] = {
                    "name": clean,
                    "owner": current_user,
                    "shared_with": [],
                    "items": {}
                }
                st.session_state.active_list_id = new_lid
                data["users"][current_user]["ultima_lista_id"] = new_lid
                st.session_state.vista = "lista"
                save_data(include_users=True)
                st.rerun()

        # Compartir lista (solo propietario)
        if is_owner:
            st.divider()
            st.markdown("**Compartir esta lista**")
            current_shared = ", ".join(active_list_obj.get("shared_with", []))
            shared_in = st.text_input("Usuarios (separados por coma)", value=current_shared, placeholder="ej: ana, luis", key="share_input")
            if st.button("Guardar compartidos", key="save_share_btn", use_container_width=True):
                valid_users = [
                    u.strip().lower() for u in shared_in.split(",")
                    if u.strip().lower() in data["users"] and u.strip().lower() != current_user
                ]
                active_list_obj["shared_with"] = list(set(valid_users))
                save_data()
                st.success("Permisos actualizados")
                st.rerun()

        # Generar lista desde historial
        st.divider()
        st.markdown("**Asistente de compra**")
        user_hist = [h for h in data.get("history", []) if str(h.get("Usuario", "")).strip().lower() == current_user]
        if user_hist:
            if st.button("🪄 Añadir mis habituales", key="gen_freq_btn", use_container_width=True):
                freq = {}
                for h in user_hist:
                    p = str(h.get("Producto", "")).strip()
                    if p:
                        freq[p] = freq.get(p, 0) + 1
                top_prods = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:8]
                for p, _ in top_prods:
                    if p not in active_items:
                        active_items[p] = {"qty": 1, "checked": False}
                save_data()
                st.rerun()

            fechas = sorted(list({str(h.get("Fecha_Compra", "")).strip() for h in user_hist if h.get("Fecha_Compra")}), reverse=True)
            if fechas:
                fecha_sel = st.selectbox("Repetir compra del día:", fechas, key="sel_fecha_hist")
                if st.button("📋 Cargar compra de esa fecha", key="load_date_btn", use_container_width=True):
                    for h in user_hist:
                        if str(h.get("Fecha_Compra", "")).strip() == fecha_sel:
                            p = str(h.get("Producto", "")).strip()
                            q = int(float(h.get("Cantidad", 1)))
                            if p:
                                if p in active_items:
                                    active_items[p]["qty"] += q
                                else:
                                    active_items[p] = {"qty": q, "checked": False}
                    save_data()
                    st.rerun()
        else:
            st.caption("Archiva compras para activar sugerencias.")

        # Archivar comprados en Historial
        if st.session_state.vista == "lista" and any(v.get("checked") for v in active_items.values()):
            st.divider()
            if st.button("📦 Archivar y vaciar comprados", type="primary", key="archive_checked", use_container_width=True):
                compra_id = f"C_{uuid.uuid4().hex[:6]}"
                fecha_hoy = datetime.now().strftime("%Y-%m-%d")
                nuevos_registros = []
                for prod, info in active_items.items():
                    if info.get("checked"):
                        nuevos_registros.append({
                            "Compra_ID": compra_id,
                            "Fecha_Compra": fecha_hoy,
                            "Usuario": current_user,
                            "Lista_Origen": active_list_name,
                            "Producto": prod,
                            "Cantidad": int(info.get("qty", 1))
                        })
                data["history"].extend(nuevos_registros)
                save_history_to_sheets(data["history"])
                active_list_obj["items"] = {k: v for k, v in active_items.items() if not v.get("checked")}
                save_data()
                st.rerun()

        if is_owner:
            st.divider()
            ren_lname = st.text_input("Renombrar", value=active_list_name, key="ren_list_input", label_visibility="collapsed")
            c_r1, c_r2 = st.columns(2)
            with c_r1:
                if st.button("Renombrar", key="ren_list_btn", use_container_width=True):
                    clean = ren_lname.strip()
                    if clean and clean != active_list_name:
                        active_list_obj["name"] = clean
                        save_data()
                        st.rerun()
            with c_r2:
                if len(user_lists) > 1:
                    if st.button("Eliminar", key="del_list_btn", use_container_width=True):
                        del data["lists"][active_lid]
                        save_data()
                        st.rerun()

        st.divider()
        c_sys1, c_sys2 = st.columns(2)
        with c_sys1:
            if st.button("Recargar", key="reload_drive_btn", use_container_width=True):
                st.session_state.app_data = ensure_structure_and_load()
                st.rerun()
        with c_sys2:
            if st.button("Salir", key="logout_btn", use_container_width=True):
                st.session_state.current_user = None
                st.rerun()

with c_view:
    view_icon = ":material/format_list_bulleted:" if st.session_state.display_mode == "iconos" else ":material/grid_view:"
    view_help = "Cambiar a vista lista" if st.session_state.display_mode == "iconos" else "Cambiar a vista cuadrícula"
    if st.button("", icon=view_icon, key="btn_toggle_view", help=view_help, use_container_width=True):
        new_mode = "lista" if st.session_state.display_mode == "iconos" else "iconos"
        st.session_state.display_mode = new_mode
        data["users"][current_user]["ultima_vista"] = new_mode
        save_users_to_sheets(data["users"])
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
            data["users"][current_user]["agrupar_cat"] = st.session_state.group_by_cat
            save_users_to_sheets(data["users"])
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
            data["users"][current_user]["agrupar_cat"] = st.session_state.group_by_cat
            save_users_to_sheets(data["users"])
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

# --- VISTA LISTA: filas de productos ---
def render_product_list_mode(items_dict, is_catalog=False):
    for name, info in items_dict.items():
        skey = slugify(name)
        meta = catalog.get(name, {"icon": "🛒", "cat": "Otros"})
        icon = html.escape(str(meta.get("icon", get_ico(name))))
        checked = info.get("checked", False) if not is_catalog else False
        qty = info.get("qty", 1) if not is_catalog else active_items.get(name, {}).get("qty", 0)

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

# --- VISTA CUADRÍCULA: rejilla fluida de columnas fijas ---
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
