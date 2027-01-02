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

PRODUCTOS_RELLENO_EXTRA = [
    ("Cebollas", "🧅", "Frutas y Verduras"),
    ("Ajos", "🧄", "Frutas y Verduras"),
    ("Zanahorias", "🥕", "Frutas y Verduras"),
    ("Pimientos", "🫑", "Frutas y Verduras"),
    ("Naranjas", "🍊", "Frutas y Verduras"),
    ("Limones", "🍋", "Frutas y Verduras"),
    ("Fresas", "🍓", "Frutas y Verduras"),
    ("Aguacates", "🥑", "Frutas y Verduras"),
    ("Brócoli", "🥦", "Frutas y Verduras"),
    ("Pepino", "🥒", "Frutas y Verduras"),
    ("Jamón cocido", "🥓", "Carnicería y Pescadería"),
    ("Atún en lata", "🥫", "Carnicería y Pescadería"),
    ("Gambas", "🦐", "Carnicería y Pescadería"),
    ("Lomo de cerdo", "🥩", "Carnicería y Pescadería"),
    ("Mantequilla", "🧈", "Lácteos y Huevos"),
    ("Nata líquida", "🥛", "Lácteos y Huevos"),
    ("Cereales", "🥣", "Panadería y Desayuno"),
    ("Mermelada", "🍓", "Panadería y Desayuno"),
    ("Tostadas", "🍞", "Panadería y Desayuno"),
    ("Chocolate", "🍫", "Panadería y Desayuno"),
    ("Tomate frito", "🍅", "Despensa"),
    ("Lentejas", "🫘", "Despensa"),
    ("Garbanzos", "🫘", "Despensa"),
    ("Sal", "🧂", "Despensa"),
    ("Azúcar", "🍬", "Despensa"),
    ("Harina", "🌾", "Despensa"),
    ("Vinagre", "🍾", "Despensa"),
    ("Aceitunas", "🫒", "Despensa"),
    ("Cerveza", "🍺", "Bebidas"),
    ("Vino", "🍷", "Bebidas"),
    ("Refresco", "🥤", "Bebidas"),
    ("Infusiones", "🍵", "Bebidas"),
    ("Lavavajillas", "🧽", "Limpieza y Hogar"),
    ("Suavizante", "🧴", "Limpieza y Hogar"),
    ("Bolsas de basura", "🗑️", "Limpieza y Hogar"),
    ("Servilletas", "🧻", "Limpieza y Hogar"),
    ("Papel de cocina", "🧻", "Limpieza y Hogar"),
    ("Lejía", "🧴", "Limpieza y Hogar"),
    ("Gel de ducha", "🧴", "Limpieza y Hogar"),
    ("Champú", "🧴", "Limpieza y Hogar"),
    ("Pasta de dientes", "🪥", "Limpieza y Hogar"),
    ("Desodorante", "🧴", "Limpieza y Hogar"),
]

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

    lists_dict = {}
    need_lists_save = False
    try:
        df_lst = conn.read(worksheet="Listas", ttl=0)
        if df_lst is not None and not df_lst.empty:
            df_lst = df_lst.fillna("")
            cols = [c.strip() for c in df_lst.columns]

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

    # Cargar pestaña Listas_Eliminadas
    deleted_lists_dict = {}
    need_del_save = False
    try:
        df_del = conn.read(worksheet="Listas_Eliminadas", ttl=0)
        if df_del is not None and not df_del.empty:
            df_del = df_del.fillna("")
            for _, row in df_del.iterrows():
                lid = str(row.get("Lista_ID", "")).strip()
                lname = str(row.get("Nombre_Lista", "")).strip()
                owner = str(row.get("Propietario", "admin")).strip().lower() or "admin"
                fecha_del = str(row.get("Fecha_Eliminacion", "")).strip()
                prod = str(row.get("Producto", "")).strip()
                if not lid or not lname:
                    continue
                if lid not in deleted_lists_dict:
                    deleted_lists_dict[lid] = {
                        "name": lname,
                        "owner": owner,
                        "deleted_at": fecha_del,
                        "items": {}
                    }
                if prod:
                    try:
                        qty = max(1, int(float(row.get("Cantidad", 1))))
                    except Exception:
                        qty = 1
                    deleted_lists_dict[lid]["items"][prod] = {"qty": qty, "checked": False}
        elif df_del is None or len(df_del.columns) == 0:
            need_del_save = True
    except Exception:
        need_del_save = True

    if need_del_save:
        df_del_init = pd.DataFrame(columns=["Lista_ID", "Nombre_Lista", "Propietario", "Fecha_Eliminacion", "Producto", "Cantidad"])
        try:
            safe_write_worksheet("Listas_Eliminadas", df_del_init)
        except Exception:
            pass

    data_obj = {
        "users": users_dict,
        "lists": lists_dict,
        "deleted_lists": deleted_lists_dict,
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

def save_deleted_lists_to_sheets(deleted_dict):
    rows = []
    for lid, linfo in deleted_dict.items():
        items = linfo.get("items", {})
        if not items:
            rows.append({
                "Lista_ID": lid,
                "Nombre_Lista": linfo["name"],
                "Propietario": linfo["owner"],
                "Fecha_Eliminacion": linfo.get("deleted_at", ""),
                "Producto": "",
                "Cantidad": 0
            })
        else:
            for prod, info in items.items():
                rows.append({
                    "Lista_ID": lid,
                    "Nombre_Lista": linfo["name"],
                    "Propietario": linfo["owner"],
                    "Fecha_Eliminacion": linfo.get("deleted_at", ""),
                    "Producto": prod,
                    "Cantidad": int(info.get("qty", 1))
                })
    df_del = pd.DataFrame(rows, columns=["Lista_ID", "Nombre_Lista", "Propietario", "Fecha_Eliminacion", "Producto", "Cantidad"])
    safe_write_worksheet("Listas_Eliminadas", df_del)

def save_all_to_sheets(data_obj, save_users=True):
    if save_users:
        save_users_to_sheets(data_obj["users"])

    cat_rows = []
    for prod, meta in data_obj["catalog"].items():
        cat_rows.append({
            "Producto": prod,
            "Icono": meta.get("icon", "🛒"),
            "Categoria": meta.get("cat", "Otros")
        })
    df_cat = pd.DataFrame(cat_rows, columns=["Producto", "Icono", "Categoria"])
    safe_write_worksheet("Catalogo", df_cat)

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

def generar_items_mas_comprado(data_obj, usuario):
    """Genera los 50 productos más comprados, rellenando hasta 50 con el catálogo si faltan."""
    freq = {}
    for h in data_obj.get("history", []):
        u_row = str(h.get("Usuario", "")).strip().lower()
        p = str(h.get("Producto", "")).strip()
        if p and u_row == usuario:
            try:
                q = max(1, int(float(h.get("Cantidad", 1))))
            except Exception:
                q = 1
            freq[p] = freq.get(p, 0) + q

    if len(freq) < 50:
        for h in data_obj.get("history", []):
            p = str(h.get("Producto", "")).strip()
            if p and p not in freq:
                try:
                    q = max(1, int(float(h.get("Cantidad", 1))))
                except Exception:
                    q = 1
                freq[p] = freq.get(p, 0) + q

    productos_50 = [p for p, _ in sorted(freq.items(), key=lambda x: x[1], reverse=True)][:50]

    for prod in data_obj.get("catalog", {}).keys():
        if len(productos_50) >= 50:
            break
        if prod not in productos_50:
            productos_50.append(prod)

    for prod, meta in CATALOGO_INICIAL.items():
        if len(productos_50) >= 50:
            break
        if prod not in productos_50:
            productos_50.append(prod)
            if prod not in data_obj["catalog"]:
                data_obj["catalog"][prod] = meta.copy()

    for prod, ico, cat in PRODUCTOS_RELLENO_EXTRA:
        if len(productos_50) >= 50:
            break
        if prod not in productos_50:
            productos_50.append(prod)
            if prod not in data_obj["catalog"]:
                data_obj["catalog"][prod] = {"icon": ico, "cat": cat}

    return {prod: {"qty": 1, "checked": False} for prod in productos_50[:50]}

def generar_items_inteligente(data_obj, usuario):
    """Calcula una lista inteligente basada en la frecuencia y periodicidad de compra en el historial."""
    user_hist = [h for h in data_obj.get("history", []) if str(h.get("Usuario", "")).strip().lower() == usuario]
    if not user_hist:
        user_hist = data_obj.get("history", [])

    if not user_hist:
        basicos = list(data_obj.get("catalog", {}).keys())[:12]
        return {p: {"qty": 1, "checked": False} for p in basicos}

    compras_por_prod = {}
    todas_fechas = set()
    for h in user_hist:
        p = str(h.get("Producto", "")).strip()
        f_str = str(h.get("Fecha_Compra", "")).strip()
        if not p or not f_str:
            continue
        todas_fechas.add(f_str)
        try:
            q = max(1, int(float(h.get("Cantidad", 1))))
        except Exception:
            q = 1
        compras_por_prod.setdefault(p, []).append((f_str, q))

    total_tickets = max(1, len(todas_fechas))
    hoy = datetime.now()
    puntuaciones = []

    for prod, registros in compras_por_prod.items():
        fechas_unicas = sorted(list({r[0] for r in registros}))
        apariciones = len(fechas_unicas)
        ratio_frecuencia = apariciones / total_tickets
        qty_media = max(1, round(sum(r[1] for r in registros) / len(registros)))

        try:
            ultima_dt = datetime.strptime(fechas_unicas[-1], "%Y-%m-%d")
            dias_desde_ultima = max(0, (hoy - ultima_dt).days)
        except Exception:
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

        score = (ratio_frecuencia * 2.0) + urgencia
        puntuaciones.append((prod, score, qty_media))

    puntuaciones.sort(key=lambda x: x[1], reverse=True)
    seleccionados = puntuaciones[:20]
    return {prod: {"qty": qty, "checked": False} for prod, _, qty in seleccionados}

def aplicar_items_a_lista(data_obj, usuario, active_lid, items_nuevos, modo_destino, nombre_nueva):
    """Aplica un diccionario de items a la lista activa o crea una lista nueva."""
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
    else:
        new_lid = f"L_{uuid.uuid4().hex[:6]}"
        clean_name = nombre_nueva.strip() or f"Lista {datetime.now().strftime('%d/%m/%y')}"
        data_obj["lists"][new_lid] = {
            "name": clean_name,
            "owner": usuario,
            "shared_with": [],
            "items": {k: {"qty": int(v.get("qty", 1)), "checked": False} for k, v in items_nuevos.items()}
        }
        return new_lid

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
    st.session_state.display_mode = "iconos"
if "group_by_cat" not in st.session_state:
    st.session_state.group_by_cat = False
if "show_add_panel" not in st.session_state:
    st.session_state.show_add_panel = False
if "list_menu_panel" not in st.session_state:
    st.session_state.list_menu_panel = None  # None | "new" | "top50" | "smart" | "recover"
if "confirm_delete_lid" not in st.session_state:
    st.session_state.confirm_delete_lid = None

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

# --- FILTRAR LISTAS ACCESIBLES (PROPIAS Y COMPARTIDAS) ---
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
can_edit_list = is_owner or (current_user in active_list_obj.get("shared_with", []))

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
        # 0. Fila de usuario arriba con iconos de línea Sincronizar y Salir alineados a la derecha
        c_usr, c_sync, c_out = st.columns([3.2, 0.7, 0.7], vertical_alignment="center")
        with c_usr:
            st.markdown(f"<div style='font-size:0.84rem; opacity:0.85;'>👤 <b>{html.escape(current_user)}</b></div>", unsafe_allow_html=True)
        with c_sync:
            if st.button("", icon=":material/sync:", key="reload_drive_btn", help="Sincronizar"):
                st.session_state.app_data = ensure_structure_and_load()
                st.rerun()
        with c_out:
            if st.button("", icon=":material/logout:", key="logout_btn", help="Salir"):
                st.session_state.current_user = None
                st.rerun()

        # 1. Desplegable de listas mediante st.expander: cada lista con su propio campo editable y papelera en fila simultáneamente
        expand_lists = (st.session_state.list_menu_panel == "new") or (st.session_state.confirm_delete_lid is not None)
        with st.expander(f"📋 {active_list_name}", expanded=expand_lists):
            # Primera opción: ➕ Nueva lista
            if st.button("➕ Nueva lista", key="btn_open_new_list", use_container_width=True):
                st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "new" else "new"
                st.session_state.confirm_delete_lid = None
                st.rerun()

            if st.session_state.list_menu_panel == "new":
                default_new_name = f"Lista {datetime.now().strftime('%d/%m/%y')}"
                new_lname = st.text_input("Nombre de la nueva lista", value=default_new_name, key="new_list_input")
                c_nl1, c_nl2 = st.columns(2)
                with c_nl1:
                    if st.button("Crear", type="primary", key="create_list_btn", use_container_width=True):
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
                            st.session_state.list_menu_panel = None
                            data["users"][current_user]["ultima_lista_id"] = new_lid
                            st.session_state.vista = "lista"
                            save_data(include_users=True)
                            st.rerun()
                with c_nl2:
                    if st.button("Cancelar", key="cancel_new_list_btn", use_container_width=True):
                        st.session_state.list_menu_panel = None
                        st.rerun()

            # Todas las listas en fila simultáneamente: selector + campo editable + papelera
            for lid, linfo in list(user_lists.items()):
                is_act = (lid == active_lid)
                l_owner = linfo["owner"]
                can_edit_this = (l_owner == current_user) or (current_user in linfo.get("shared_with", []))
                can_del_this = (l_owner == current_user) and (len(user_lists) > 1)
                shared_badge = f" (de {l_owner})" if l_owner != current_user else ""

                c_sel, c_txt, c_del = st.columns([0.65, 3.25, 0.7], vertical_alignment="center")
                with c_sel:
                    sel_icon = ":material/radio_button_checked:" if is_act else ":material/radio_button_unchecked:"
                    if st.button("", icon=sel_icon, key=f"sel_lst_{lid}", help="Activar esta lista"):
                        st.session_state.active_list_id = lid
                        st.session_state.list_menu_panel = None
                        st.session_state.confirm_delete_lid = None
                        data["users"][current_user]["ultima_lista_id"] = lid
                        save_users_to_sheets(data["users"])
                        st.session_state.vista = "lista"
                        st.rerun()
                with c_txt:
                    edited_val = st.text_input(
                        f"Nombre {lid}",
                        value=linfo["name"],
                        key=f"exp_rename_{lid}",
                        label_visibility="collapsed",
                        disabled=not can_edit_this,
                        help=f"Toca para editar el nombre{shared_badge}"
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
                                "items": {k: {"qty": int(v.get("qty", 1)), "checked": False} for k, v in linfo.get("items", {}).items()}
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

        # 2. Asistente con 3 botones: Lo más comprado, Lista inteligente y Recuperar lista
        st.divider()
        st.markdown("**Asistente**")

        if st.button("🏆 Lo más comprado (50)", key="btn_open_top50", use_container_width=True):
            st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "top50" else "top50"
            st.rerun()

        if st.session_state.list_menu_panel == "top50":
            dest_top = st.radio(
                "Destino",
                options=["Lista nueva", "Añadir a la activa"],
                horizontal=True,
                key="radio_dest_top50",
                label_visibility="collapsed"
            )
            nombre_top = ""
            if dest_top == "Lista nueva":
                nombre_top = st.text_input(
                    "Nombre de lista",
                    value=f"Lo más comprado {datetime.now().strftime('%d/%m/%y')}",
                    key="inp_name_top50"
                )
            c_t1, c_t2 = st.columns(2)
            with c_t1:
                if st.button("Aplicar", type="primary", key="apply_top50_btn", use_container_width=True, disabled=(dest_top == "Añadir a la activa" and not can_edit_list)):
                    items_top = generar_items_mas_comprado(data, current_user)
                    target_lid = aplicar_items_a_lista(data, current_user, active_lid, items_top, dest_top, nombre_top)
                    st.session_state.active_list_id = target_lid
                    st.session_state.list_menu_panel = None
                    data["users"][current_user]["ultima_lista_id"] = target_lid
                    st.session_state.vista = "lista"
                    save_data(include_users=True)
                    st.rerun()
            with c_t2:
                if st.button("Cancelar", key="cancel_top50_btn", use_container_width=True):
                    st.session_state.list_menu_panel = None
                    st.rerun()

        if st.button("🧠 Lista inteligente", key="btn_open_smart", use_container_width=True):
            st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "smart" else "smart"
            st.rerun()

        if st.session_state.list_menu_panel == "smart":
            st.caption("Calculada según tu frecuencia y ritmo de compra.")
            dest_smart = st.radio(
                "Destino inteligente",
                options=["Lista nueva", "Añadir a la activa"],
                horizontal=True,
                key="radio_dest_smart",
                label_visibility="collapsed"
            )
            nombre_smart = ""
            if dest_smart == "Lista nueva":
                nombre_smart = st.text_input(
                    "Nombre de lista",
                    value=f"Compra inteligente {datetime.now().strftime('%d/%m/%y')}",
                    key="inp_name_smart"
                )
            c_s1, c_s2 = st.columns(2)
            with c_s1:
                if st.button("Aplicar", type="primary", key="apply_smart_btn", use_container_width=True, disabled=(dest_smart == "Añadir a la activa" and not can_edit_list)):
                    items_smart = generar_items_inteligente(data, current_user)
                    target_lid = aplicar_items_a_lista(data, current_user, active_lid, items_smart, dest_smart, nombre_smart)
                    st.session_state.active_list_id = target_lid
                    st.session_state.list_menu_panel = None
                    data["users"][current_user]["ultima_lista_id"] = target_lid
                    st.session_state.vista = "lista"
                    save_data(include_users=True)
                    st.rerun()
            with c_s2:
                if st.button("Cancelar", key="cancel_smart_btn", use_container_width=True):
                    st.session_state.list_menu_panel = None
                    st.rerun()

        if st.button("♻️ Recuperar lista", key="btn_open_recover", use_container_width=True):
            st.session_state.list_menu_panel = None if st.session_state.list_menu_panel == "recover" else "recover"
            st.rerun()

        if st.session_state.list_menu_panel == "recover":
            fuentes_rec = {}
            for lid, linfo in user_lists.items():
                if linfo.get("items"):
                    fuentes_rec[f"ACT|{lid}"] = f"[Activa] {linfo['name']} ({len(linfo['items'])} prod.)"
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
                sel_rec_key = st.selectbox(
                    "Selecciona lista origen",
                    options=list(fuentes_rec.keys()),
                    format_func=lambda k: fuentes_rec[k],
                    key="sel_recover_source"
                )
                dest_rec = st.radio(
                    "Destino recuperar",
                    options=["Lista nueva", "Añadir a la activa"],
                    horizontal=True,
                    key="radio_dest_rec",
                    label_visibility="collapsed"
                )
                src_type, src_lid = sel_rec_key.split("|", 1)
                src_obj = user_lists[src_lid] if src_type == "ACT" else data["deleted_lists"][src_lid]
                nombre_rec = ""
                if dest_rec == "Lista nueva":
                    nombre_rec = st.text_input(
                        "Nombre de lista",
                        value=f"{src_obj['name']} (copia)",
                        key="inp_name_rec"
                    )
                c_r1, c_r2 = st.columns(2)
                with c_r1:
                    if st.button("Recuperar", type="primary", key="apply_rec_btn", use_container_width=True, disabled=(dest_rec == "Añadir a la activa" and not can_edit_list)):
                        items_rec = {k: {"qty": int(v.get("qty", 1)), "checked": False} for k, v in src_obj.get("items", {}).items()}
                        target_lid = aplicar_items_a_lista(data, current_user, active_lid, items_rec, dest_rec, nombre_rec)
                        st.session_state.active_list_id = target_lid
                        st.session_state.list_menu_panel = None
                        data["users"][current_user]["ultima_lista_id"] = target_lid
                        st.session_state.vista = "lista"
                        save_data(include_users=True)
                        st.rerun()
                with c_r2:
                    if st.button("Cancelar", key="cancel_rec_btn", use_container_width=True):
                        st.session_state.list_menu_panel = None
                        st.rerun()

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
                share_lid = st.selectbox(
                    "Lista",
                    options=owned_list_ids,
                    index=default_share_idx,
                    format_func=lambda lid: data["lists"][lid]["name"],
                    key="sel_share_list"
                )
                target_list_obj = data["lists"][share_lid]
                current_shared_users = [u for u in target_list_obj.get("shared_with", []) if u in other_users]

                selected_share_users = st.multiselect(
                    "Usuarios (pueden editar)",
                    options=other_users,
                    default=current_shared_users,
                    placeholder="Selecciona usuarios...",
                    key=f"ms_share_users_{share_lid}"
                )
                if st.button("Guardar compartidos", key="save_share_btn", use_container_width=True):
                    target_list_obj["shared_with"] = list(selected_share_users)
                    save_data()
                    st.success("Permisos actualizados")
                    st.rerun()

        # 4. Archivar comprados en Historial
        if can_edit_list and st.session_state.vista == "lista" and any(v.get("checked") for v in active_items.values()):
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
        if st.button("Añadir productos", key="btn_toggle_add", disabled=not can_edit_list):
            st.session_state.show_add_panel = not st.session_state.show_add_panel
            st.rerun()
    with c_act2:
        shop_type = "primary" if st.session_state.modo_compra else "secondary"
        if st.button("", icon=":material/shopping_cart:", key="btn_modo_compra", type=shop_type, help="Modo comprando", disabled=not can_edit_list):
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
if st.session_state.show_add_panel and (can_edit_list or st.session_state.vista == "catalogo"):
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

                    if st.session_state.vista == "lista" and can_edit_list:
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
            if not is_catalog and st.session_state.modo_compra and can_edit_list:
                if st.button(name, key=f"chk_{skey}", use_container_width=True):
                    active_items[name]["checked"] = not checked
                    save_data()
                    st.rerun()
            else:
                st.markdown(f'<div class="flat-name-static">{html.escape(str(name))}</div>', unsafe_allow_html=True)

        with c3:
            if st.button("−", key=f"dec_{'cat' if is_catalog else 'lst'}_{skey}", disabled=not can_edit_list):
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
            if st.button("+", key=f"inc_{'cat' if is_catalog else 'lst'}_{skey}", disabled=not can_edit_list):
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
                if not is_catalog and st.session_state.modo_compra and can_edit_list:
                    lbl = "En carrito ✓" if checked else "Marcar"
                    if st.button(lbl, key=f"gchk_{skey}", use_container_width=True):
                        active_items[name]["checked"] = not checked
                        save_data()
                        st.rerun()
                else:
                    with st.container():
                        st.markdown('<span class="grid-qty-row-marker"></span>', unsafe_allow_html=True)
                        if st.button("−", key=f"gdec_{'cat' if is_catalog else 'lst'}_{skey}", disabled=not can_edit_list):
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
                        if st.button("+", key=f"ginc_{'cat' if is_catalog else 'lst'}_{skey}", disabled=not can_edit_list):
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
