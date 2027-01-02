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

# --- CONFIGURACIÓN Y ESTILOS ---
st.set_page_config(page_title="Mi Compra", page_icon="🛒", layout="wide", initial_sidebar_state="collapsed")

css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.css")
if os.path.exists(css_path):
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# CSS adicional para asegurar que los botones del asistente muestren el icono de línea arriba y el texto debajo centrado
st.markdown(
    """
    <style>
    .asistente-row + div [data-testid="stHorizontalBlock"] [data-testid="stButton"] button {
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        gap: 0.25rem !important;
        padding: 0.55rem 0.3rem !important;
        min-height: 4.3rem !important;
        line-height: 1.15 !important;
    }
    .asistente-row + div [data-testid="stHorizontalBlock"] [data-testid="stButton"] button p {
        font-size: 0.76rem !important;
        margin: 0 !important;
        text-align: center !important;
        white-space: normal !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- CONSTANTES ---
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

PRODUCTOS_RELLENO_EXTRA = [
    ("Cebollas", "🧅", "Frutas y Verduras"), ("Ajos", "🧄", "Frutas y Verduras"),
    ("Zanahorias", "🥕", "Frutas y Verduras"), ("Pimientos", "🫑", "Frutas y Verduras"),
    ("Naranjas", "🍊", "Frutas y Verduras"), ("Limones", "🍋", "Frutas y Verduras"),
    ("Fresas", "🍓", "Frutas y Verduras"), ("Aguacates", "🥑", "Frutas y Verduras"),
    ("Brócoli", "🥦", "Frutas y Verduras"), ("Pepino", "🥒", "Frutas y Verduras"),
    ("Jamón cocido", "🥓", "Carnicería y Pescadería"), ("Atún en lata", "🥫", "Carnicería y Pescadería"),
    ("Gambas", "🦐", "Carnicería y Pescadería"), ("Lomo de cerdo", "🥩", "Carnicería y Pescadería"),
    ("Mantequilla", "🧈", "Lácteos y Huevos"), ("Nata líquida", "🥛", "Lácteos y Huevos"),
    ("Cereales", "🥣", "Panadería y Desayuno"), ("Mermelada", "🍓", "Panadería y Desayuno"),
    ("Tostadas", "🍞", "Panadería y Desayuno"), ("Chocolate", "🍫", "Panadería y Desayuno"),
    ("Tomate frito", "🍅", "Despensa"), ("Lentejas", "🫘", "Despensa"),
    ("Garbanzos", "🫘", "Despensa"), ("Sal", "🧂", "Despensa"),
    ("Azúcar", "🍬", "Despensa"), ("Harina", "🌾", "Despensa"),
    ("Vinagre", "🍾", "Despensa"), ("Aceitunas", "🫒", "Despensa"),
    ("Cerveza", "🍺", "Bebidas"), ("Vino", "🍷", "Bebidas"),
    ("Refresco", "🥤", "Bebidas"), ("Infusiones", "🍵", "Bebidas"),
    ("Lavavajillas", "🧽", "Limpieza y Hogar"), ("Suavizante", "🧴", "Limpieza y Hogar"),
    ("Bolsas de basura", "🗑️", "Limpieza y Hogar"), ("Servilletas", "🧻", "Limpieza y Hogar"),
    ("Papel de cocina", "🧻", "Limpieza y Hogar"), ("Lejía", "🧴", "Limpieza y Hogar"),
    ("Gel de ducha", "🧴", "Limpieza y Hogar"), ("Champú", "🧴", "Limpieza y Hogar"),
    ("Pasta de dientes", "🪥", "Limpieza y Hogar"), ("Desodorante", "🧴", "Limpieza y Hogar"),
]

COLS_USUARIOS = ["Usuario", "Password_Hash", "Ultima_Vista", "Agrupar_Cat", "Ultima_Lista_ID"]
COLS_CATALOGO = ["Producto", "Icono", "Categoria"]
COLS_LISTAS = ["Lista_ID", "Nombre_Lista", "Propietario", "Compartido_Con", "Producto", "Cantidad", "Comprado"]
COLS_HISTORIAL = ["Compra_ID", "Fecha_Compra", "Usuario", "Lista_Origen", "Producto", "Cantidad"]
COLS_ELIMINADAS = ["Lista_ID", "Nombre_Lista", "Propietario", "Fecha_Eliminacion", "Producto", "Cantidad"]

conn = st.connection("gsheets", type=GSheetsConnection)

# --- UTILIDADES ---
def hash_pass(pwd):
    return hashlib.sha256(str(pwd).strip().encode("utf-8")).hexdigest()

def parse_bool(val):
    return val if isinstance(val, bool) else str(val).strip().upper() in ("TRUE", "1", "SI", "SÍ", "YES", "VERDADERO")

def parse_qty(val, default=1):
    try:
        return max(1, int(float(val)))
    except Exception:
        return default

def slugify(text):
    return re.sub(r'[^a-zA-Z0-9]', '_', str(text))

def safe_read_df(worksheet_name):
    try:
        df = conn.read(worksheet=worksheet_name, ttl=0)
        return df.fillna("") if df is not None and not df.empty else None
    except Exception:
        return None

def safe_write_worksheet(worksheet_name, df):
    try:
        conn.update(worksheet=worksheet_name, data=df)
    except Exception as e:
        if "WorksheetNotFound" in type(e).__name__ or "WorksheetNotFound" in str(e):
            conn.create(worksheet=worksheet_name, data=df)
        else:
            raise e

# --- PERSISTENCIA GOOGLE SHEETS ---
def save_users_to_sheets(users_dict):
    rows = [
        {
            "Usuario": u,
            "Password_Hash": info.get("password_hash", ""),
            "Ultima_Vista": info.get("ultima_vista", "iconos"),
            "Agrupar_Cat": bool(info.get("agrupar_cat", False)),
            "Ultima_Lista_ID": info.get("ultima_lista_id", ""),
        }
        for u, info in users_dict.items()
    ]
    safe_write_worksheet("Usuarios", pd.DataFrame(rows, columns=COLS_USUARIOS))

def save_deleted_lists_to_sheets(deleted_dict):
    rows = []
    for lid, linfo in deleted_dict.items():
        items = linfo.get("items") or {"": {"qty": 0}}
        for prod, info in items.items():
            rows.append({
                "Lista_ID": lid,
                "Nombre_Lista": linfo["name"],
                "Propietario": linfo["owner"],
                "Fecha_Eliminacion": linfo.get("deleted_at", ""),
                "Producto": prod,
                "Cantidad": int(info.get("qty", 1)) if prod else 0,
            })
    safe_write_worksheet("Listas_Eliminadas", pd.DataFrame(rows, columns=COLS_ELIMINADAS))

def save_history_to_sheets(history_rows):
    safe_write_worksheet("Historial", pd.DataFrame(history_rows, columns=COLS_HISTORIAL))

def save_all_to_sheets(data_obj, save_users=True):
    if save_users:
        save_users_to_sheets(data_obj["users"])

    cat_rows = [
        {"Producto": prod, "Icono": meta.get("icon", "🛒"), "Categoria": meta.get("cat", "Otros")}
        for prod, meta in data_obj["catalog"].items()
    ]
    safe_write_worksheet("Catalogo", pd.DataFrame(cat_rows, columns=COLS_CATALOGO))

    list_rows = []
    for lid, linfo in data_obj["lists"].items():
        shared_str = ",".join(linfo.get("shared_with", []))
        items = linfo.get("items") or {"": {"qty": 0, "checked": False}}
        for prod, info in items.items():
            list_rows.append({
                "Lista_ID": lid,
                "Nombre_Lista": linfo["name"],
                "Propietario": linfo["owner"],
                "Compartido_Con": shared_str,
                "Producto": prod,
                "Cantidad": int(info.get("qty", 1)) if prod else 0,
                "Comprado": bool(info.get("checked", False)) if prod else False,
            })
    safe_write_worksheet("Listas", pd.DataFrame(list_rows, columns=COLS_LISTAS))

def save_data(include_users=False):
    save_all_to_sheets(st.session_state.app_data, save_users=include_users)

def ensure_structure_and_load():
    users_dict = {}
    df_u = safe_read_df("Usuarios")
    if df_u is not None:
        for _, row in df_u.iterrows():
            u = str(row.get("Usuario", "")).strip().lower()
            if u:
                users_dict[u] = {
                    "password_hash": str(row.get("Password_Hash", "")).strip(),
                    "ultima_vista": str(row.get("Ultima_Vista", "iconos")).strip() or "iconos",
                    "agrupar_cat": parse_bool(row.get("Agrupar_Cat", False)),
                    "ultima_lista_id": str(row.get("Ultima_Lista_ID", "")).strip(),
                }
    if not users_dict:
        users_dict["admin"] = {
            "password_hash": hash_pass("1234"),
            "ultima_vista": "iconos",
            "agrupar_cat": False,
            "ultima_lista_id": "L001",
        }
        save_users_to_sheets(users_dict)

    catalog_dict = {}
    need_cat_save = False
    df_cat = safe_read_df("Catalogo")
    if df_cat is not None:
        for _, row in df_cat.iterrows():
            prod = str(row.get("Producto", "")).strip()
            if prod:
                ico = str(row.get("Icono", "")).strip() or get_ico(prod)
                cat = str(row.get("Categoria", "")).strip()
                catalog_dict[prod] = {"icon": ico, "cat": cat if cat in CATEGORIAS else "Otros"}
    if not catalog_dict:
        catalog_dict = {k: v.copy() for k, v in CATALOGO_INICIAL.items()}
        need_cat_save = True

    lists_dict = {}
    need_lists_save = False
    df_lst = safe_read_df("Listas")
    if df_lst is not None:
        cols = [c.strip() for c in df_lst.columns]
        if "Lista_ID" not in cols and "Lista" in cols:
            name_to_id = {}
            for _, row in df_lst.iterrows():
                lname = str(row.get("Lista", "")).strip()
                prod = str(row.get("Producto", "")).strip()
                if not lname:
                    continue
                if lname not in name_to_id:
                    lid = f"L{len(name_to_id) + 1:03d}"
                    name_to_id[lname] = lid
                    lists_dict[lid] = {"name": lname, "owner": "admin", "shared_with": [], "items": {}}
                if prod:
                    lists_dict[name_to_id[lname]]["items"][prod] = {
                        "qty": parse_qty(row.get("Cantidad", 1)),
                        "checked": parse_bool(row.get("Comprado", False)),
                    }
            need_lists_save = True
        else:
            for _, row in df_lst.iterrows():
                lid = str(row.get("Lista_ID", "")).strip()
                lname = str(row.get("Nombre_Lista", "")).strip()
                if not lid or not lname:
                    continue
                if lid not in lists_dict:
                    shared_raw = str(row.get("Compartido_Con", "")).strip()
                    lists_dict[lid] = {
                        "name": lname,
                        "owner": str(row.get("Propietario", "admin")).strip().lower() or "admin",
                        "shared_with": [x.strip().lower() for x in shared_raw.split(",") if x.strip()],
                        "items": {},
                    }
                prod = str(row.get("Producto", "")).strip()
                if prod:
                    lists_dict[lid]["items"][prod] = {
                        "qty": parse_qty(row.get("Cantidad", 1)),
                        "checked": parse_bool(row.get("Comprado", False)),
                    }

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
                },
            }
        }
        need_lists_save = True

    df_h = safe_read_df("Historial")
    history_rows = df_h.to_dict("records") if df_h is not None else []
    if df_h is None:
        try:
            save_history_to_sheets([])
        except Exception:
            pass

    deleted_lists_dict = {}
    df_del = safe_read_df("Listas_Eliminadas")
    if df_del is not None:
        for _, row in df_del.iterrows():
            lid = str(row.get("Lista_ID", "")).strip()
            lname = str(row.get("Nombre_Lista", "")).strip()
            if not lid or not lname:
                continue
            if lid not in deleted_lists_dict:
                deleted_lists_dict[lid] = {
                    "name": lname,
                    "owner": str(row.get("Propietario", "admin")).strip().lower() or "admin",
                    "deleted_at": str(row.get("Fecha_Eliminacion", "")).strip(),
                    "items": {},
                }
            prod = str(row.get("Producto", "")).strip()
            if prod:
                deleted_lists_dict[lid]["items"][prod] = {"qty": parse_qty(row.get("Cantidad", 1)), "checked": False}
    else:
        try:
            save_deleted_lists_to_sheets({})
        except Exception:
            pass

    data_obj = {
        "users": users_dict,
        "lists": lists_dict,
        "deleted_lists": deleted_lists_dict,
        "catalog": catalog_dict,
        "history": history_rows,
    }
    if need_cat_save or need_lists_save:
        save_all_to_sheets(data_obj, save_users=False)

    return data_obj

# --- ASISTENTE DE LISTAS ---
def generar_items_mas_comprado(data_obj, usuario):
    freq = {}
    for h in data_obj.get("history", []):
        p = str(h.get("Producto", "")).strip()
        if p and str(h.get("Usuario", "")).strip().lower() == usuario:
            freq[p] = freq.get(p, 0) + parse_qty(h.get("Cantidad", 1))

    if len(freq) < 50:
        for h in data_obj.get("history", []):
            p = str(h.get("Producto", "")).strip()
            if p and p not in freq:
                freq[p] = freq.get(p, 0) + parse_qty(h.get("Cantidad", 1))

    productos_50 = [p for p, _ in sorted(freq.items(), key=lambda x: x[1], reverse=True)][:50]

    fuentes_extra = (
        [(p, m["icon"], m["cat"]) for p, m in data_obj.get("catalog", {}).items()]
        + [(p, m["icon"], m["cat"]) for p, m in CATALOGO_INICIAL.items()]
        + PRODUCTOS_RELLENO_EXTRA
    )
    for prod, ico, cat in fuentes_extra:
        if len(productos_50) >= 50:
            break
        if prod not in productos_50:
            productos_50.append(prod)
            data_obj["catalog"].setdefault(prod, {"icon": ico, "cat": cat})

    return {prod: {"qty": 1, "checked": False} for prod in productos_50[:50]}

def generar_items_inteligente(data_obj, usuario):
    user_hist = [h for h in data_obj.get("history", []) if str(h.get("Usuario", "")).strip().lower() == usuario]
    if not user_hist:
        user_hist = data_obj.get("history", [])
    if not user_hist:
        return {p: {"qty": 1, "checked": False} for p in list(data_obj.get("catalog", {}).keys())[:12]}

    compras_por_prod = {}
    todas_fechas = set()
    for h in user_hist:
        p = str(h.get("Producto", "")).strip()
        f_str = str(h.get("Fecha_Compra", "")).strip()
        if p and f_str:
            todas_fechas.add(f_str)
            compras_por_prod.setdefault(p, []).append((f_str, parse_qty(h.get("Cantidad", 1))))

    total_tickets = max(1, len(todas_fechas))
    hoy = datetime.now()
    puntuaciones = []

    for prod, registros in compras_por_prod.items():
        fechas_unicas = sorted({r[0] for r in registros})
        apariciones = len(fechas_unicas)
        qty_media = max(1, round(sum(r[1] for r in registros) / len(registros)))

        try:
            ultima_dt = datetime.strptime(fechas_unicas[-1], "%Y-%m-%d")
            dias_desde_ultima = max(0, (hoy - ultima_dt).days)
        except Exception:
            ultima_dt = hoy
            dias_desde_ultima = 7

        if apariciones >= 2:
            try:
                primera_dt = datetime.strptime(fechas_unicas[0], "%Y-%m-%d")
                intervalo_medio = max(1.0, (ultima_dt - primera_dt).days / (apariciones - 1))
            except Exception:
                intervalo_medio = 7.0
            urgencia = min(2.5, dias_desde_ultima / intervalo_medio)
        else:
            urgencia = 1.0 if dias_desde_ultima >= 5 else 0.4

        score = (apariciones / total_tickets) * 2.0 + urgencia
        puntuaciones.append((prod, score, qty_media))

    puntuaciones.sort(key=lambda x: x[1], reverse=True)
    return {prod: {"qty": qty, "checked": False} for prod, _, qty in puntuaciones[:20]}

def aplicar_items_a_lista(data_obj, usuario, active_lid, items_nuevos, modo_destino, nombre_nueva):
    if modo_destino == "Añadir a la activa":
        target_items = data_obj["lists"][active_lid]["items"]
        for prod, info in items_nuevos.items():
            q = int(info.get("qty", 1))
            if prod in target_items:
                target_items[prod]["qty"] += q
                target_items[prod]["checked"] = False
            else:
                target_items[prod] = {"qty": q, "checked": False}
        return active_lid

    new_lid = f"L_{uuid.uuid4().hex[:6]}"
    clean_name = nombre_nueva.strip() or f"Lista {datetime.now().strftime('%d/%m/%y')}"
    data_obj["lists"][new_lid] = {
        "name": clean_name,
        "owner": usuario,
        "shared_with": [],
        "items": {k: {"qty": int(v.get("qty", 1)), "checked": False} for k, v in items_nuevos.items()},
    }
    return new_lid

# --- ESTADO DE SESIÓN ---
STATE_DEFAULTS = {
    "current_user": None,
    "vista": "lista",
    "modo_compra": False,
    "display_mode": "iconos",
    "group_by_cat": False,
    "show_add_panel": False,
    "list_menu_panel": None,  # None | "new" | "top50" | "smart" | "recover"
    "confirm_delete_lid": None,
}
for k, v in STATE_DEFAULTS.items():
    st.session_state.setdefault(k, v)

if "app_data" not in st.session_state:
    st.session_state.app_data = ensure_structure_and_load()

data = st.session_state.app_data

def set_active_list(lid, save_user=True):
    st.session_state.active_list_id = lid
    st.session_state.list_menu_panel = None
    st.session_state.confirm_delete_lid = None
    st.session_state.vista = "lista"
    data["users"][current_user]["ultima_lista_id"] = lid
    if save_user:
        save_users_to_sheets(data["users"])

# --- PANTALLA DE LOGIN / REGISTRO ---
if not st.session_state.current_user:
    st.markdown("## Mi Compra")
    tab_login, tab_reg = st.tabs(["Iniciar sesión", "Crear cuenta"])

    with tab_login:
        u_in = st.text_input("Usuario", key="login_user").strip().lower()
        p_in = st.text_input("Contraseña", type="password", key="login_pass")
        if st.button("Entrar", icon=":material/login:", type="primary", use_container_width=True):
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
        if st.button("Registrarme", icon=":material/person_add:", type="primary", use_container_width=True):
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
                    "ultima_lista_id": new_lid,
                }
                data["lists"][new_lid] = {"name": "Mi Lista", "owner": new_u, "shared_with": [], "items": {}}
                save_data(include_users=True)
                st.session_state.current_user = new_u
                st.session_state.display_mode = "iconos"
                st.session_state.group_by_cat = False
                st.session_state.active_list_id = new_lid
                st.rerun()
    st.stop()

# --- CONTEXTO DEL USUARIO Y LISTA ACTIVA ---
current_user = st.session_state.current_user
user_lists = {
    lid: linfo for lid, linfo in data["lists"].items()
    if linfo["owner"] == current_user or current_user in linfo.get("shared_with", [])
}

if not user_lists:
    new_lid = f"L_{uuid.uuid4().hex[:6]}"
    data["lists"][new_lid] = {"name": "Mi Lista", "owner": current_user, "shared_with": [], "items": {}}
    save_data()
    user_lists = {new_lid: data["lists"][new_lid]}

active_lid = st.session_state.get("active_list_id", "")
if active_lid not in user_lists:
    active_lid = next(iter(user_lists))
    st.session_state.active_list_id = active_lid

active_list_obj = data["lists"][active_lid]
active_list_name = active_list_obj["name"]
active_items = active_list_obj["items"]
catalog = data["catalog"]
is_owner = active_list_obj["owner"] == current_user
can_edit_list = is_owner or (current_user in active_list_obj.get("shared_with", []))

# --- BARRA SUPERIOR ---
c_tab1, c_tab2, c_edit, c_view = st.columns([1.35, 1.15, 1.35, 0.55], vertical_alignment="center")

with c_tab1:
    st.markdown('<span class="top-bar-marker"></span>', unsafe_allow_html=True)
    if st.session_state.vista == "lista":
        st.markdown('<span class="tab-active-marker"></span>', unsafe_allow_html=True)
    if st.button(active_list_name, key="nav_lista", use_container_width=True):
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
        # 0. Usuario + Sincronizar + Salir (iconos de línea)
        c_usr, c_sync, c_out = st.columns([3.2, 0.7, 0.7], vertical_alignment="center")
        with c_usr:
            st.markdown(
                f"<div style='display:flex; align-items:center; gap:0.35rem; font-size:0.84rem; opacity:0.85;'>"
                f"<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'>"
                f"<path d='M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2'/><circle cx='12' cy='7' r='4'/></svg>"
                f"<b>{html.escape(current_user)}</b></div>",
                unsafe_allow_html=True,
            )
        with c_sync:
            if st.button("", icon=":material/sync:", key="reload_drive_btn", help="Sincronizar"):
                st.session_state.app_data = ensure_structure_and_load()
                st.rerun()
        with c_out:
            if st.button("", icon=":material/logout:", key="logout_btn", help="Salir"):
                st.session_state.current_user = None
                st.rerun()

        # 1. Desplegable de listas con st.expander (iconos de línea)
        expand_lists = (st.session_state.list_menu_panel == "new") or (st.session_state.confirm_delete_lid is not None)
        with st.expander(active_list_name, icon=":material/list_alt:", expanded=expand_lists):
            if st.button("Nueva lista", icon=":material/add:", key="btn_open_new_list", use_container_width=True):
                st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "new" else "new"
                st.session_state.confirm_delete_lid = None
                st.rerun()

            if st.session_state.list_menu_panel == "new":
                new_lname = st.text_input("Nombre de la nueva lista", value=f"Lista {datetime.now().strftime('%d/%m/%y')}", key="new_list_input")
                c_nl1, c_nl2 = st.columns(2)
                with c_nl1:
                    if st.button("Crear", type="primary", key="create_list_btn", use_container_width=True):
                        clean = new_lname.strip()
                        if clean:
                            new_lid = f"L_{uuid.uuid4().hex[:6]}"
                            data["lists"][new_lid] = {"name": clean, "owner": current_user, "shared_with": [], "items": {}}
                            set_active_list(new_lid, save_user=False)
                            save_data(include_users=True)
                            st.rerun()
                with c_nl2:
                    if st.button("Cancelar", key="cancel_new_list_btn", use_container_width=True):
                        st.session_state.list_menu_panel = None
                        st.rerun()

            for lid, linfo in list(user_lists.items()):
                l_owner = linfo["owner"]
                can_edit_this = (l_owner == current_user) or (current_user in linfo.get("shared_with", []))
                can_del_this = (l_owner == current_user) and (len(user_lists) > 1)
                shared_badge = f" (de {l_owner})" if l_owner != current_user else ""

                c_sel, c_txt, c_del = st.columns([0.65, 3.25, 0.7], vertical_alignment="center")
                with c_sel:
                    sel_icon = ":material/radio_button_checked:" if lid == active_lid else ":material/radio_button_unchecked:"
                    if st.button("", icon=sel_icon, key=f"sel_lst_{lid}", help="Activar esta lista"):
                        set_active_list(lid)
                        st.rerun()
                with c_txt:
                    edited_val = st.text_input(
                        f"Nombre {lid}",
                        value=linfo["name"],
                        key=f"exp_rename_{lid}",
                        label_visibility="collapsed",
                        disabled=not can_edit_this,
                        help=f"Toca para editar el nombre{shared_badge}",
                    )
                    if can_edit_this and edited_val.strip() and edited_val.strip() != linfo["name"]:
                        linfo["name"] = edited_val.strip()
                        save_data()
                        st.rerun()
                with c_del:
                    if st.button("", icon=":material/delete:", key=f"exp_trash_{lid}", disabled=not can_del_this, help="Eliminar lista"):
                        st.session_state.confirm_delete_lid = None if st.session_state.confirm_delete_lid == lid else lid
                        st.session_state.list_menu_panel = None
                        st.rerun()

                if st.session_state.confirm_delete_lid == lid and can_del_this:
                    st.caption(f"¿Eliminar «{linfo['name']}»? Se guardará en listas eliminadas.")
                    c_cd1, c_cd2 = st.columns(2)
                    with c_cd1:
                        if st.button("Confirmar", type="primary", key=f"exp_conf_del_{lid}", use_container_width=True):
                            data.setdefault("deleted_lists", {})[lid] = {
                                "name": linfo["name"],
                                "owner": linfo["owner"],
                                "deleted_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "items": {k: {"qty": int(v.get("qty", 1)), "checked": False} for k, v in linfo.get("items", {}).items()},
                            }
                            save_deleted_lists_to_sheets(data["deleted_lists"])
                            del data["lists"][lid]
                            st.session_state.confirm_delete_lid = None
                            save_data()
                            st.rerun()
                    with c_cd2:
                        if st.button("Cancelar", key=f"exp_canc_del_{lid}", use_container_width=True):
                            st.session_state.confirm_delete_lid = None
                            st.rerun()

        # 2. Asistente: iconos de línea en una sola fila con texto debajo centrado
        st.divider()
        st.markdown("**Asistente**")
        st.markdown('<span class="asistente-row"></span>', unsafe_allow_html=True)

        c_as1, c_as2, c_as3 = st.columns(3, vertical_alignment="center")
        with c_as1:
            if st.button(
                "Lo más comprado",
                icon=":material/leaderboard:",
                key="btn_open_top50",
                type="primary" if st.session_state.list_menu_panel == "top50" else "secondary",
                use_container_width=True,
                help="Top 50 productos más comprados",
            ):
                st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "top50" else "top50"
                st.rerun()
        with c_as2:
            if st.button(
                "Lista inteligente",
                icon=":material/auto_awesome:",
                key="btn_open_smart",
                type="primary" if st.session_state.list_menu_panel == "smart" else "secondary",
                use_container_width=True,
                help="Sugerencia según frecuencia y ritmo de compra",
            ):
                st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "smart" else "smart"
                st.rerun()
        with c_as3:
            if st.button(
                "Recuperar lista",
                icon=":material/history:",
                key="btn_open_recover",
                type="primary" if st.session_state.list_menu_panel == "recover" else "secondary",
                use_container_width=True,
                help="Recuperar lista activa o eliminada",
            ):
                st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "recover" else "recover"
                st.rerun()

        def render_asistente_panel(panel_id, default_name, generator_fn, caption=None):
            if caption:
                st.caption(caption)
            dest = st.radio(
                f"Destino_{panel_id}",
                options=["Lista nueva", "Añadir a la activa"],
                horizontal=True,
                key=f"radio_dest_{panel_id}",
                label_visibility="collapsed",
            )
            nombre_nueva = st.text_input("Nombre de lista", value=default_name, key=f"inp_name_{panel_id}") if dest == "Lista nueva" else ""
            c_a1, c_a2 = st.columns(2)
            with c_a1:
                if st.button("Aplicar", type="primary", key=f"apply_{panel_id}_btn", use_container_width=True, disabled=(dest == "Añadir a la activa" and not can_edit_list)):
                    items_gen = generator_fn()
                    target_lid = aplicar_items_a_lista(data, current_user, active_lid, items_gen, dest, nombre_nueva)
                    set_active_list(target_lid, save_user=False)
                    save_data(include_users=True)
                    st.rerun()
            with c_a2:
                if st.button("Cancelar", key=f"cancel_{panel_id}_btn", use_container_width=True):
                    st.session_state.list_menu_panel = None
                    st.rerun()

        if st.session_state.list_menu_panel == "top50":
            render_asistente_panel(
                "top50",
                f"Lo más comprado {datetime.now().strftime('%d/%m/%y')}",
                lambda: generar_items_mas_comprado(data, current_user),
                caption="50 productos más comprados.",
            )
        elif st.session_state.list_menu_panel == "smart":
            render_asistente_panel(
                "smart",
                f"Compra inteligente {datetime.now().strftime('%d/%m/%y')}",
                lambda: generar_items_inteligente(data, current_user),
                caption="Calculada según tu frecuencia y ritmo de compra.",
            )
        elif st.session_state.list_menu_panel == "recover":
            fuentes_rec = {
                f"ACT|{lid}": f"[Activa] {linfo['name']} ({len(linfo['items'])} prod.)"
                for lid, linfo in user_lists.items() if linfo.get("items")
            }
            for lid, linfo in data.get("deleted_lists", {}).items():
                if linfo.get("owner") == current_user or current_user == "admin":
                    f_tag = f" - {linfo['deleted_at']}" if linfo.get("deleted_at") else ""
                    fuentes_rec[f"DEL|{lid}"] = f"[Eliminada] {linfo['name']}{f_tag}"

            if not fuentes_rec:
                st.caption("No hay listas activas ni eliminadas disponibles para recuperar.")
                if st.button("Cerrar", key="close_rec_empty", use_container_width=True):
                    st.session_state.list_menu_panel = None
                    st.rerun()
            else:
                sel_rec_key = st.selectbox("Selecciona lista origen", options=list(fuentes_rec.keys()), format_func=lambda k: fuentes_rec[k], key="sel_recover_source")
                src_type, src_lid = sel_rec_key.split("|", 1)
                src_obj = user_lists[src_lid] if src_type == "ACT" else data["deleted_lists"][src_lid]
                render_asistente_panel(
                    "recover",
                    f"{src_obj['name']} (copia)",
                    lambda: {k: {"qty": int(v.get("qty", 1)), "checked": False} for k, v in src_obj.get("items", {}).items()},
                )

        # 3. Compartir con otros usuarios
        owned_list_ids = [lid for lid, linfo in data["lists"].items() if linfo["owner"] == current_user]
        other_users = sorted([u for u in data["users"].keys() if u != current_user])
        if owned_list_ids:
            st.divider()
            st.markdown("**Compartir con otros usuarios**")
            if not other_users:
                st.caption("No hay otros usuarios registrados.")
            else:
                default_share_idx = owned_list_ids.index(active_lid) if active_lid in owned_list_ids else 0
                share_lid = st.selectbox("Lista", options=owned_list_ids, index=default_share_idx, format_func=lambda lid: data["lists"][lid]["name"], key="sel_share_list")
                target_list_obj = data["lists"][share_lid]
                selected_share_users = st.multiselect(
                    "Usuarios (pueden editar)",
                    options=other_users,
                    default=[u for u in target_list_obj.get("shared_with", []) if u in other_users],
                    placeholder="Selecciona usuarios...",
                    key=f"ms_share_users_{share_lid}",
                )
                if st.button("Guardar compartidos", icon=":material/share:", key="save_share_btn", use_container_width=True):
                    target_list_obj["shared_with"] = list(selected_share_users)
                    save_data()
                    st.success("Permisos actualizados")
                    st.rerun()

        # 4. Archivar comprados en Historial (icono de línea)
        if can_edit_list and st.session_state.vista == "lista" and any(v.get("checked") for v in active_items.values()):
            st.divider()
            if st.button("Archivar y vaciar comprados", icon=":material/inventory_2:", type="primary", key="archive_checked", use_container_width=True):
                compra_id = f"C_{uuid.uuid4().hex[:6]}"
                fecha_hoy = datetime.now().strftime("%Y-%m-%d")
                data["history"].extend([
                    {
                        "Compra_ID": compra_id,
                        "Fecha_Compra": fecha_hoy,
                        "Usuario": current_user,
                        "Lista_Origen": active_list_name,
                        "Producto": prod,
                        "Cantidad": int(info.get("qty", 1)),
                    }
                    for prod, info in active_items.items() if info.get("checked")
                ])
                save_history_to_sheets(data["history"])
                active_list_obj["items"] = {k: v for k, v in active_items.items() if not v.get("checked")}
                save_data()
                st.rerun()

with c_view:
    is_icons = st.session_state.display_mode == "iconos"
    view_icon = ":material/format_list_bulleted:" if is_icons else ":material/grid_view:"
    view_help = "Cambiar a vista lista" if is_icons else "Cambiar a vista cuadrícula"
    if st.button("", icon=view_icon, key="btn_toggle_view", help=view_help, use_container_width=True):
        new_mode = "lista" if is_icons else "iconos"
        st.session_state.display_mode = new_mode
        data["users"][current_user]["ultima_vista"] = new_mode
        save_users_to_sheets(data["users"])
        st.rerun()

# --- FILA DE ACCIONES ---
c_act1, c_act2, c_act3 = st.columns([1.8, 0.35, 0.35], vertical_alignment="center")
is_list_view = st.session_state.vista == "lista"

with c_act1:
    st.markdown('<span class="act-row"></span><span class="btn-add-marker"></span>', unsafe_allow_html=True)
    add_label = "Añadir productos" if is_list_view else "Nuevo en catálogo"
    if st.button(add_label, key="btn_toggle_add", disabled=(is_list_view and not can_edit_list)):
        st.session_state.show_add_panel = not st.session_state.show_add_panel
        st.rerun()

with c_act2:
    if is_list_view:
        shop_type = "primary" if st.session_state.modo_compra else "secondary"
        if st.button("", icon=":material/shopping_cart:", key="btn_modo_compra", type=shop_type, help="Modo comprando", disabled=not can_edit_list):
            st.session_state.modo_compra = not st.session_state.modo_compra
            st.rerun()
    else:
        st.empty()

with c_act3:
    cat_type = "primary" if st.session_state.group_by_cat else "secondary"
    if st.button("", icon=":material/label:", key="btn_group_cat", type=cat_type, help="Agrupar por categorías"):
        st.session_state.group_by_cat = not st.session_state.group_by_cat
        data["users"][current_user]["agrupar_cat"] = st.session_state.group_by_cat
        save_users_to_sheets(data["users"])
        st.rerun()

# --- FORMULARIO DE ALTA DE PRODUCTOS ---
if st.session_state.show_add_panel and (can_edit_list or not is_list_view):
    with st.container(border=True):
        c_in1, c_in2 = st.columns([2, 1])
        with c_in1:
            prod_input = st.text_input("Producto", placeholder="Ej. Aguacates", key="add_prod_name", label_visibility="collapsed")
        with c_in2:
            prod_qty = st.number_input("Cant.", min_value=1, value=1, step=1, key="add_prod_qty", label_visibility="collapsed") if is_list_view else 1

        existing_meta = next((cinfo for cname, cinfo in catalog.items() if cname.lower() == prod_input.strip().lower()), None) if prod_input.strip() else None
        default_cat = existing_meta["cat"] if existing_meta else "Otros"
        suggested_ico = existing_meta["icon"] if existing_meta else (get_ico(prod_input) if prod_input.strip() else "🛒")

        c_cat, c_ico = st.columns([1.4, 1])
        with c_cat:
            cat_sel = st.selectbox("Categoría", CATEGORIAS, index=CATEGORIAS.index(default_cat), key="add_prod_cat", label_visibility="collapsed")
        with c_ico:
            emoji_list = [suggested_ico] + [e for e in EMOJIS_SUGERIDOS if e != suggested_ico]
            ico_sel = st.selectbox("Icono", emoji_list, key="add_prod_ico", label_visibility="collapsed")

        c_b1, c_b2 = st.columns(2)
        with c_b1:
            if st.button("Guardar", type="primary", use_container_width=True, key="save_new_prod"):
                clean_p = prod_input.strip()
                if clean_p:
                    matched_name = next((cname for cname in catalog if cname.lower() == clean_p.lower()), clean_p)
                    catalog[matched_name] = {"icon": ico_sel, "cat": cat_sel}
                    if is_list_view and can_edit_list:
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

# --- MUTACIONES DE CANTIDAD ---
def adjust_item_qty(name, delta, is_catalog):
    if is_catalog:
        if delta > 0:
            if name in active_items:
                active_items[name]["qty"] += 1
            else:
                active_items[name] = {"qty": 1, "checked": False}
            save_data()
            st.rerun()
        elif name in active_items:
            if active_items[name]["qty"] > 1:
                active_items[name]["qty"] -= 1
            else:
                del active_items[name]
            save_data()
            st.rerun()
    else:
        if delta > 0:
            active_items[name]["qty"] += 1
        elif active_items[name]["qty"] > 1:
            active_items[name]["qty"] -= 1
        else:
            del active_items[name]
        save_data()
        st.rerun()

# --- RENDERIZADO DE PRODUCTOS (iconos de producto en color) ---
def render_product_list_mode(items_dict, is_catalog=False):
    prefix = "cat" if is_catalog else "lst"
    for name, info in items_dict.items():
        skey = slugify(name)
        meta = catalog.get(name, {"icon": "🛒", "cat": "Otros"})
        icon = html.escape(str(meta.get("icon", get_ico(name))))
        checked = False if is_catalog else info.get("checked", False)
        qty = active_items.get(name, {}).get("qty", 0) if is_catalog else info.get("qty", 1)

        c1, c2, c3, c4, c5 = st.columns([1, 3, 1, 1, 1], vertical_alignment="center")
        with c1:
            st.markdown(f'<span class="flat-item-marker"></span><div class="flat-ico">{icon}</div>', unsafe_allow_html=True)
        with c2:
            if not is_catalog and st.session_state.modo_compra and can_edit_list:
                if st.button(name, key=f"chk_{skey}", use_container_width=True):
                    active_items[name]["checked"] = not checked
                    save_data()
                    st.rerun()
            else:
                st.markdown(f'<div class="flat-name-static">{html.escape(str(name))}</div>', unsafe_allow_html=True)
        with c3:
            if st.button("−", key=f"dec_{prefix}_{skey}", disabled=not can_edit_list):
                adjust_item_qty(name, -1, is_catalog)
        with c4:
            st.markdown(f'<div class="flat-qty-val">{qty}</div>', unsafe_allow_html=True)
        with c5:
            if st.button("+", key=f"inc_{prefix}_{skey}", disabled=not can_edit_list):
                adjust_item_qty(name, 1, is_catalog)

def render_product_grid_mode(items_dict, is_catalog=False):
    if not items_dict:
        return
    prefix = "cat" if is_catalog else "lst"
    with st.container():
        st.markdown('<span class="icon-grid-wrap-marker"></span>', unsafe_allow_html=True)
        for name, info in items_dict.items():
            skey = slugify(name)
            meta = catalog.get(name, {"icon": "🛒", "cat": "Otros"})
            icon = html.escape(str(meta.get("icon", get_ico(name))))
            checked = False if is_catalog else info.get("checked", False)
            qty = active_items.get(name, {}).get("qty", 0) if is_catalog else info.get("qty", 1)
            card_class = "icon-card checked" if checked else "icon-card"

            with st.container(border=True):
                st.markdown(
                    f'<div class="{card_class}">'
                    f'<div class="icon-card-emoji">{icon}</div>'
                    f'<div class="icon-card-title">{html.escape(str(name))}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                if not is_catalog and st.session_state.modo_compra and can_edit_list:
                    if st.button("En carrito", icon=":material/check:", key=f"gchk_{skey}", use_container_width=True) if checked else st.button("Marcar", key=f"gchk_{skey}", use_container_width=True):
                        active_items[name]["checked"] = not checked
                        save_data()
                        st.rerun()
                else:
                    with st.container():
                        st.markdown('<span class="grid-qty-row-marker"></span>', unsafe_allow_html=True)
                        if st.button("−", key=f"gdec_{prefix}_{skey}", disabled=not can_edit_list):
                            adjust_item_qty(name, -1, is_catalog)
                        st.markdown(f'<div class="grid-qty-box">{qty}</div>', unsafe_allow_html=True)
                        if st.button("+", key=f"ginc_{prefix}_{skey}", disabled=not can_edit_list):
                            adjust_item_qty(name, 1, is_catalog)

def render_items(items_dict, is_catalog=False):
    if not items_dict:
        st.info("No hay productos aquí todavía.")
        return

    render_fn = render_product_list_mode if st.session_state.display_mode == "lista" else render_product_grid_mode
    if st.session_state.group_by_cat:
        grouped = {c: {} for c in CATEGORIAS}
        for name, info in items_dict.items():
            cat = catalog.get(name, {}).get("cat", "Otros")
            grouped.setdefault(cat, {})[name] = info
        for cat in CATEGORIAS:
            if grouped[cat]:
                st.markdown(f'<div class="cat-header">{cat}</div>', unsafe_allow_html=True)
                render_fn(grouped[cat], is_catalog=is_catalog)
    else:
        render_fn(items_dict, is_catalog=is_catalog)

# --- PANTALLA PRINCIPAL ---
if is_list_view:
    if not active_items:
        st.info(f"La lista «{active_list_name}» está vacía. Pulsa en «Añadir productos» o ve a «Catálogo».")
    else:
        pendientes = {k: v for k, v in active_items.items() if not v.get("checked")}
        comprados = {k: v for k, v in active_items.items() if v.get("checked")}
        render_items(pendientes, is_catalog=False)
        if comprados:
            st.markdown(f'<div class="carrito-badge">En el carrito ({len(comprados)})</div>', unsafe_allow_html=True)
            render_items(comprados, is_catalog=False)
else:
    render_items(catalog, is_catalog=True)
