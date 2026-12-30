import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

st.set_page_config(
    page_title="Lista de la compra", page_icon="🛍️", layout="centered"
)

# --- ESTILOS MODERNOS Y TIPOGRAFÍA ---
st.markdown(
    """
    <style>
    @import url('https://googleapis.com');
    
    html, body, [class*="css"] {
        font-family: 'Quicksand', sans-serif;
    }
    .titulo-app {
        font-family: 'Quicksand', sans-serif;
        font-weight: 700;
        font-size: 2.1rem;
        color: #2E7D32;
        margin-bottom: 0.2rem;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .stButton > button {
        border-radius: 12px;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    /* Tarjeta modo iconos */
    .icon-card {
        background-color: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 14px;
        padding: 12px 6px;
        text-align: center;
        margin-bottom: 6px;
    }
    .icon-card-emoji {
        font-size: 2.2rem;
        line-height: 1.2;
    }
    .icon-card-title {
        font-weight: 700;
        font-size: 0.9rem;
        margin-top: 4px;
        color: #212529;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .icon-card-qty {
        font-size: 0.78rem;
        color: #6c757d;
    }
    </style>
""",
    unsafe_allow_html=True,
)

conn = st.connection("gsheets", type=GSheetsConnection)

COLS_LISTA = [
    "producto",
    "categoria",
    "cantidad",
    "en_carrito",
    "nombre_lista",
]

# --- DICCIONARIO INTELIGENTE DE ICONOS ---
ICONOS_CATEGORIA = {
    "frutería": "🍎",
    "verduras": "🥦",
    "lácteos": "🥛",
    "carnicería": "🥩",
    "pescadería": "🐟",
    "panadería": "🥖",
    "despensa": "🥫",
    "limpieza": "🧹",
    "congelados": "❄️",
    "bebidas": "🥤",
    "higiene": "🧴",
    "mascotas": "🐾",
}

ICONOS_PRODUCTO = {
    "leche": "🥛",
    "pan": "🥖",
    "plátano": "🍌",
    "manzana": "🍎",
    "naranja": "🍊",
    "huevo": "🥚",
    "aceite": "🫒",
    "pollo": "🍗",
    "carne": "🥩",
    "pescado": "🐟",
    "salmón": "🍣",
    "atún": "🥫",
    "arroz": "🍚",
    "pasta": "🍝",
    "macarrones": "🍝",
    "tomate": "🍅",
    "patata": "🥔",
    "cebolla": "🧅",
    "ajo": "🧄",
    "lechuga": "🥬",
    "zanahoria": "🥕",
    "queso": "🧀",
    "yogur": "🥣",
    "mantequilla": "🧈",
    "agua": "💧",
    "vino": "🍷",
    "cerveza": "🍺",
    "zumo": "🧃",
    "café": "☕",
    "galletas": "🍪",
    "chocolate": "🍫",
    "helado": "🍨",
    "pizza": "🍕",
    "papel": "🧻",
    "jabón": "🧼",
    "detergente": "🫧",
    "lejía": "🧪",
    "champú": "🧴",
    "dientes": "🪥",
}


def obtener_icono_cat(cat):
  c = str(cat).lower().strip()
  for k, v in ICONOS_CATEGORIA.items():
    if k in c:
      return v
  return "📦"


def obtener_icono_prod(prod, cat=""):
  p = str(prod).lower().strip()
  for k, v in ICONOS_PRODUCTO.items():
    if k in p:
      return v
  return obtener_icono_cat(cat)


def leer_desde_google():
  lista = conn.read(worksheet="ListaActual", ttl=0).dropna(how="all")
  catalogo = conn.read(worksheet="Catalogo", ttl=0).dropna(how="all")

  if lista.empty or "producto" not in lista.columns:
    lista = pd.DataFrame(columns=COLS_LISTA)
  else:
    if "nombre_lista" not in lista.columns:
      lista["nombre_lista"] = "General"
    lista["nombre_lista"] = (
        lista["nombre_lista"].fillna("General").replace("", "General")
    )
    lista["en_carrito"] = lista["en_carrito"].astype(bool)
    lista = lista[COLS_LISTA]

  if catalogo.empty or "producto" not in catalogo.columns:
    catalogo = pd.DataFrame(
        columns=["producto", "categoria", "veces_comprado"]
    )
  else:
    catalogo["veces_comprado"] = (
        pd.to_numeric(catalogo["veces_comprado"], errors="coerce")
        .fillna(1)
        .astype(int)
    )

  st.session_state.todas_listas_df = lista
  st.session_state.catalogo_df = catalogo

  listas_en_sheet = sorted(lista["nombre_lista"].unique().tolist())
  if not listas_en_sheet:
    listas_en_sheet = ["General"]
  if "listas_disponibles" not in st.session_state:
    st.session_state.listas_disponibles = listas_en_sheet
  else:
    st.session_state.listas_disponibles = sorted(
        list(set(st.session_state.listas_disponibles + listas_en_sheet))
    )


if (
    "todas_listas_df" not in st.session_state
    or "catalogo_df" not in st.session_state
):
  leer_desde_google()


def guardar_todas_listas(df):
  st.session_state.todas_listas_df = df
  conn.update(worksheet="ListaActual", data=df)


def guardar_catalogo(df):
  st.session_state.catalogo_df = df
  conn.update(worksheet="Catalogo", data=df)


def anadir_producto(prod, cat, cant, lista_activa):
  prod_final = prod.strip().capitalize()
  cat_final = cat.strip().capitalize()

  nuevo_row = pd.DataFrame([{
      "producto": prod_final,
      "categoria": cat_final,
      "cantidad": cant,
      "en_carrito": False,
      "nombre_lista": lista_activa,
  }])
  nueva_total = pd.concat(
      [st.session_state.todas_listas_df, nuevo_row], ignore_index=True
  )
  guardar_todas_listas(nueva_total)

  cat_df = st.session_state.catalogo_df.copy()
  if prod_final in cat_df["producto"].values:
    cat_df.loc[cat_df["producto"] == prod_final, "veces_comprado"] += 1
    cat_df.loc[cat_df["producto"] == prod_final, "categoria"] = cat_final
  else:
    nuevo_cat = pd.DataFrame([{
        "producto": prod_final,
        "categoria": cat_final,
        "veces_comprado": 1,
    }])
    cat_df = pd.concat([cat_df, nuevo_cat], ignore_index=True)
  guardar_catalogo(cat_df)


todas_listas_df = st.session_state.todas_listas_df
catalogo_df = st.session_state.catalogo_df

# ==========================================
# MENÚ SÁNDWICH LATERAL (Gestión de listas y herramientas)
# ==========================================
with st.sidebar:
  st.markdown("### 🗂️ Mis Listas")
  lista_activa = st.selectbox(
      "Lista seleccionada:",
      st.session_state.listas_disponibles,
      key="selector_lista_activa",
  )

  with st.expander("➕ Nueva lista o Duplicar"):
    nueva_nombre = st.text_input(
        "Crear lista vacía:", placeholder="Ej. Mercadona..."
    )
    if st.button("Crear vacía", type="primary", width="stretch"):
      if nueva_nombre.strip():
        nombre_limpio = nueva_nombre.strip().capitalize()
        if nombre_limpio not in st.session_state.listas_disponibles:
          st.session_state.listas_disponibles.append(nombre_limpio)
          st.session_state.listas_disponibles.sort()
        st.session_state.selector_lista_activa = nombre_limpio
        st.rerun()

    st.divider()
    lista_origen = st.selectbox(
        "Duplicar desde:",
        st.session_state.listas_disponibles,
        index=st.session_state.listas_disponibles.index(lista_activa),
    )
    nombre_copia = st.text_input(
        "Nombre copia:", value=f"{lista_origen} (Copia)"
    )
    if st.button("Duplicar lista", width="stretch"):
      if nombre_copia.strip():
        destino_limpio = nombre_copia.strip().capitalize()
        items_origen = todas_listas_df[
            todas_listas_df["nombre_lista"] == lista_origen
        ].copy()
        if not items_origen.empty:
          items_origen["nombre_lista"] = destino_limpio
          items_origen["en_carrito"] = False
          sin_destino = todas_listas_df[
              todas_listas_df["nombre_lista"] != destino_limpio
          ]
          guardar_todas_listas(
              pd.concat([sin_destino, items_origen], ignore_index=True)
          )
        if destino_limpio not in st.session_state.listas_disponibles:
          st.session_state.listas_disponibles.append(destino_limpio)
          st.session_state.listas_disponibles.sort()
        st.session_state.selector_lista_activa = destino_limpio
        st.rerun()

  st.divider()
  st.markdown("### ⚡ Acciones rápidas")
  if st.button("✨ Cargar Top 15 habituales", width="stretch"):
    if not catalogo_df.empty:
      top = catalogo_df.sort_values(
          by=["veces_comprado", "producto"], ascending=[False, True]
      ).head(15)
      nuevos = pd.DataFrame({
          "producto": top["producto"],
          "categoria": top["categoria"],
          "cantidad": "1",
          "en_carrito": False,
          "nombre_lista": lista_activa,
      })
      otras_listas = todas_listas_df[
          todas_listas_df["nombre_lista"] != lista_activa
      ]
      lista_actual_df = todas_listas_df[
          todas_listas_df["nombre_lista"] == lista_activa
      ]
      actual_combinada = pd.concat([lista_actual_df, nuevos]).drop_duplicates(
          subset=["producto"]
      )
      guardar_todas_listas(
          pd.concat([otras_listas, actual_combinada], ignore_index=True)
      )
      st.rerun()

  if st.button(f"🧹 Vaciar '{lista_activa}'", width="stretch"):
    otras_listas = todas_listas_df[
        todas_listas_df["nombre_lista"] != lista_activa
    ].reset_index(drop=True)
    guardar_todas_listas(otras_listas)
    st.rerun()

  if len(st.session_state.listas_disponibles) > 1:
    if st.button(f"🗑️ Eliminar lista '{lista_activa}'", width="stretch"):
      restantes = todas_listas_df[
          todas_listas_df["nombre_lista"] != lista_activa
      ].reset_index(drop=True)
      guardar_todas_listas(restantes)
      st.session_state.listas_disponibles.remove(lista_activa)
      st.rerun()

  st.divider()
  if st.button("🔄 Sincronizar con Google Drive", width="stretch"):
    leer_desde_google()
    st.toast("¡Sincronizado!", icon="☁️")
    st.rerun()

@st.dialog("➕ Añadir a la lista")
def modal_anadir_producto():
  tab_hist, tab_nuevo = st.tabs(["⭐ De mis habituales", "🆕 Producto nuevo"])

  with tab_hist:
    opciones = ["Elige un producto..."]
    mapa = {}
    if not catalogo_df.empty:
      cat_ord = catalogo_df.sort_values(
          by=["categoria", "veces_comprado", "producto"],
          ascending=[True, False, True],
      )
      for _, row in cat_ord.iterrows():
        ico = obtener_icono_prod(row["producto"], row["categoria"])
        etiqueta = (
            f"{ico} [{row['categoria']}] {row['producto']}"
            f" (x{row['veces_comprado']})"
        )
        opciones.append(etiqueta)
        mapa[etiqueta] = (row["producto"], row["categoria"])

    sel = st.selectbox("Buscar producto:", opciones)
    cant_h = st.text_input("Cantidad:", value="1", key="cant_m_hist")
    if st.button("Añadir a la lista", type="primary", width="stretch"):
      if sel != "Elige un producto...":
        p_pre, c_pre = mapa[sel]
        anadir_producto(p_pre, c_pre, cant_h, lista_activa)
        st.rerun()

  with tab_nuevo:
    cats = sorted(
        list(
            set(
                catalogo_df["categoria"].dropna().tolist()
                + todas_listas_df["categoria"].dropna().tolist()
                + [
                    "Frutería",
                    "Lácteos",
                    "Limpieza",
                    "Despensa",
                    "Carnicería",
                    "Panadería",
                    "Congelados",
                    "Bebidas",
                ]
            )
        )
    )
    prod_n = st.text_input("Nombre del producto:", placeholder="Ej. Aguacates")
    cant_n = st.text_input("Cantidad:", value="1", key="cant_m_new")
    cat_s = st.selectbox("Categoría:", cats)
    cat_n = st.text_input("O categoría nueva:", placeholder="Ej. Bio")
    if st.button("Guardar y añadir", type="primary", width="stretch"):
      if prod_n.strip():
        cat_final = cat_n.strip() if cat_n.strip() else cat_s
        anadir_producto(prod_n, cat_final, cant_n, lista_activa)
        st.rerun()


@st.dialog("✏️ Editar producto")
def modal_editar_item(idx, row):
  nuevo_nombre = st.text_input("Producto:", value=row["producto"])
  nueva_cat = st.text_input("Categoría:", value=row["categoria"])
  nueva_cant = st.text_input("Cantidad:", value=str(row["cantidad"]))
  c1, c2 = st.columns(2)
  if c1.button("💾 Guardar", type="primary", width="stretch"):
    todas_listas_df.at[idx, "producto"] = nuevo_nombre.strip().capitalize()
    todas_listas_df.at[idx, "categoria"] = nueva_cat.strip().capitalize()
    todas_listas_df.at[idx, "cantidad"] = nueva_cant.strip()
    guardar_todas_listas(todas_listas_df)
    st.rerun()
  if c2.button("🗑️ Eliminar", width="stretch"):
    guardar_todas_listas(
        todas_listas_df.drop(index=idx).reset_index(drop=True)
    )
    st.rerun()


st.markdown(
    '<div class="titulo-app">🛍️ Lista de la compra</div>',
    unsafe_allow_html=True,
)
st.caption(
    f"Lista activa: **{lista_activa}** · Menú **`☰`** arriba a la izquierda"
    " para cambiar de lista"
)

c_add, c_mode, c_view = st.columns([2, 2, 1.5])
if c_add.button("➕ Añadir", type="primary", width="stretch"):
  modal_anadir_producto()

modo_comprando = c_mode.toggle("🛒 Comprando", value=False)
vista_iconos = c_view.toggle("⊞ Iconos", value=False)

lista_df = todas_listas_df[
    todas_listas_df["nombre_lista"] == lista_activa
].copy()
tab_lista, tab_catalogo = st.tabs([f"📋 {lista_activa}", "📖 Catálogo"])

with tab_lista:
  if lista_df.empty:
    st.info(
        f"La lista **{lista_activa}** está vacía. Toca **➕ Añadir** arriba."
    )
  else:
    pendientes = lista_df[~lista_df["en_carrito"]]
    comprados = lista_df[lista_df["en_carrito"]]

    if modo_comprando:
      st.progress(
          len(comprados) / len(lista_df),
          text=f"En el carrito: {len(comprados)} de {len(lista_df)}",
      )

    if pendientes.empty and modo_comprando:
      st.success(f"🎉 ¡Compra de '{lista_activa}' completada!")
    else:
      for cat in sorted(pendientes["categoria"].unique()):
        st.markdown(f"#### {obtener_icono_cat(cat)} {cat}")
        items_cat = pendientes[pendientes["categoria"] == cat].sort_values(
            by="producto"
        )

        if vista_iconos:
          cols = st.columns(3)
          for i, (idx, row) in enumerate(items_cat.iterrows()):
            ico_p = obtener_icono_prod(row["producto"], cat)
            with cols[i % 3]:
              st.markdown(
                  f'<div class="icon-card"><div'
                  f' class="icon-card-emoji">{ico_p}</div><div'
                  f' class="icon-card-title">{row["producto"]}</div><div'
                  f' class="icon-card-qty">{row["cantidad"]}</div></div>',
                  unsafe_allow_html=True,
              )
              if modo_comprando:
                if st.button("✔️", key=f"ic_c_{idx}", width="stretch"):
                  todas_listas_df.at[idx, "en_carrito"] = True
                  guardar_todas_listas(todas_listas_df)
                  st.rerun()
              else:
                if st.button("✏️", key=f"ic_e_{idx}", width="stretch"):
                  modal_editar_item(idx, row)
        else:
          for idx, row in items_cat.iterrows():
            ico_p = obtener_icono_prod(row["producto"], cat)
            if modo_comprando:
              if st.checkbox(
                  f"{ico_p} **{row['producto']}** — `{row['cantidad']}`",
                  value=False,
                  key=f"chk_{idx}",
              ):
                todas_listas_df.at[idx, "en_carrito"] = True
                guardar_todas_listas(todas_listas_df)
                st.rerun()
            else:
              col_txt, col_ed = st.columns([5, 1])
              col_txt.markdown(
                  f"{ico_p} **{row['producto']}** · `{row['cantidad']}`"
              )
              if col_ed.button("✏️", key=f"ed_{idx}", width="stretch"):
                modal_editar_item(idx, row)

    if not comprados.empty:
      st.divider()
      with st.expander(
          f"✅ Ya en el carrito ({len(comprados)})", expanded=modo_comprando
      ):
        for idx, row in comprados.iterrows():
          ico_p = obtener_icono_prod(row["producto"], row["categoria"])
          if not st.checkbox(
              f"{ico_p} ~~{row['producto']} ({row['cantidad']})~~",
              value=True,
              key=f"unchk_{idx}",
          ):
            todas_listas_df.at[idx, "en_carrito"] = False
            guardar_todas_listas(todas_listas_df)
            st.rerun()

        if st.button(
            "🏁 Finalizar compra (Limpiar tachados)",
            type="primary",
            width="stretch",
        ):
          mantener = ~(
              (todas_listas_df["nombre_lista"] == lista_activa)
              & (todas_listas_df["en_carrito"])
          )
          guardar_todas_listas(
              todas_listas_df[mantener].reset_index(drop=True)
          )
          st.rerun()

with tab_catalogo:
  st.caption(
      f"Toca **➕** para añadir directo a **{lista_activa}**."
  )
  if catalogo_df.empty:
    st.info("Tu catálogo está vacío. Añade productos con **➕ Añadir**.")
  else:
    cat_ord = catalogo_df.sort_values(
        by=["categoria", "veces_comprado", "producto"],
        ascending=[True, False, True],
    )
    for cat in sorted(cat_ord["categoria"].unique()):
      st.markdown(f"#### {obtener_icono_cat(cat)} {cat}")
      items_cat = cat_ord[cat_ord["categoria"] == cat]

      if vista_iconos:
        cols = st.columns(3)
        for i, (idx, row) in enumerate(items_cat.iterrows()):
          ico_p = obtener_icono_prod(row["producto"], cat)
          with cols[i % 3]:
            st.markdown(
                f'<div class="icon-card"><div'
                f' class="icon-card-emoji">{ico_p}</div><div'
                f' class="icon-card-title">{row["producto"]}</div><div'
                f' class="icon-card-qty">x{row["veces_comprado"]}</div></div>',
                unsafe_allow_html=True,
            )
            if st.button("➕", key=f"ci_a_{idx}", width="stretch"):
              anadir_producto(row["producto"], cat, "1", lista_activa)
              st.toast(f"{row['producto']} añadido", icon="🛒")
              st.rerun()
      else:
        for idx, row in items_cat.iterrows():
          ico_p = obtener_icono_prod(row["producto"], cat)
          c_info, c_add_cat = st.columns([5, 1.3])
          c_info.markdown(
              f"{ico_p} **{row['producto']}** *(x{row['veces_comprado']})*"
          )
          if c_add_cat.button("➕", key=f"ca_{idx}", width="stretch"):
            anadir_producto(row["producto"], cat, "1", lista_activa)
            st.toast(f"{row['producto']} añadido", icon="🛒")
            st.rerun()
