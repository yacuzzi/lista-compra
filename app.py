import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="Compra Familiar", page_icon="🛒", layout="centered")

st.markdown(
    """
    <style>
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.6rem;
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


def leer_desde_google():
  lista = conn.read(worksheet="ListaActual", ttl=0).dropna(how="all")
  catalogo = conn.read(worksheet="Catalogo", ttl=0).dropna(how="all")

  if not lista.empty:
    if "nombre_lista" not in lista.columns:
      lista["nombre_lista"] = "General"
    lista["nombre_lista"] = (
        lista["nombre_lista"].fillna("General").replace("", "General")
    )
    lista["en_carrito"] = lista["en_carrito"].astype(bool)
    lista = lista[COLS_LISTA]
  else:
    lista = pd.DataFrame(columns=COLS_LISTA)

  if catalogo.empty:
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

col_tit, col_sync = st.columns([4, 1])
col_tit.title("🛒 Compra Familiar")
if col_sync.button(
    "🔄", help="Sincronizar con Google Drive", width="stretch"
):
  leer_desde_google()
  st.toast("¡Sincronizado con Drive!", icon="☁️")
  st.rerun()

with st.container(border=True):
  c_sel, c_new = st.columns([3, 2])
  lista_activa = c_sel.selectbox(
      "📋 Lista activa:",
      st.session_state.listas_disponibles,
      key="selector_lista_activa",
  )

  with c_new.popover("➕ Gestionar listas", width="stretch"):
    nueva_nombre = st.text_input(
        "Crear lista vacía:", placeholder="Ej. Mercadona, Frutería..."
    )
    if st.button("Crear lista vacía", type="primary", width="stretch"):
      if nueva_nombre.strip():
        nombre_limpio = nueva_nombre.strip().capitalize()
        if nombre_limpio not in st.session_state.listas_disponibles:
          st.session_state.listas_disponibles.append(nombre_limpio)
          st.session_state.listas_disponibles.sort()
        st.session_state.selector_lista_activa = nombre_limpio
        st.rerun()

    st.divider()
    st.markdown("**📋 Duplicar lista existente**")
    lista_origen = st.selectbox(
        "Copiar productos de:",
        st.session_state.listas_disponibles,
        index=st.session_state.listas_disponibles.index(lista_activa),
        key="origen_duplicado",
    )
    nombre_copia = st.text_input(
        "Nombre de la copia:",
        value=f"{lista_origen} (Copia)",
        key="nombre_duplicado",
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
          nueva_total = pd.concat(
              [sin_destino, items_origen], ignore_index=True
          )
          guardar_todas_listas(nueva_total)

        if destino_limpio not in st.session_state.listas_disponibles:
          st.session_state.listas_disponibles.append(destino_limpio)
          st.session_state.listas_disponibles.sort()

        st.session_state.selector_lista_activa = destino_limpio
        st.toast(f"Lista '{destino_limpio}' creada", icon="📋")
        st.rerun()

    if len(st.session_state.listas_disponibles) > 1:
      st.divider()
      if st.button(f"🗑️ Eliminar '{lista_activa}'", width="stretch"):
        restantes = todas_listas_df[
            todas_listas_df["nombre_lista"] != lista_activa
        ].reset_index(drop=True)
        guardar_todas_listas(restantes)
        st.session_state.listas_disponibles.remove(lista_activa)
        st.rerun()
lista_df = todas_listas_df[
    todas_listas_df["nombre_lista"] == lista_activa
].copy()

tab_comprar, tab_preparar, tab_catalogo = st.tabs(
    ["🛍️ Comprando", "📝 Preparar Lista", "⚙️ Catálogo"]
)

with tab_comprar:
  if lista_df.empty:
    st.info(
        f"La lista **{lista_activa}** está vacía. Ve a **📝 Preparar Lista**"
        " para añadir productos."
    )
  else:
    pendientes = lista_df[~lista_df["en_carrito"]]
    comprados = lista_df[lista_df["en_carrito"]]

    m1, m2, m3 = st.columns(3)
    m1.metric("Pendientes", len(pendientes))
    m2.metric("En carrito", len(comprados))
    m3.metric("Total", len(lista_df))

    st.progress(len(comprados) / len(lista_df))
    st.divider()

    if pendientes.empty:
      st.success(f"🎉 ¡Compra de '{lista_activa}' completada!")
    else:
      for cat in sorted(pendientes["categoria"].unique()):
        with st.container(border=True):
          st.markdown(f"#### 📂 {cat}")
          items_cat = pendientes[pendientes["categoria"] == cat].sort_values(
              by="producto"
          )
          for idx, row in items_cat.iterrows():
            if st.checkbox(
                f"**{row['producto']}** — `{row['cantidad']}`",
                value=False,
                key=f"chk_{lista_activa}_{idx}",
            ):
              todas_listas_df.at[idx, "en_carrito"] = True
              guardar_todas_listas(todas_listas_df)
              st.rerun()

    if not comprados.empty:
      with st.expander(
          f"✅ Ya en el carrito ({len(comprados)})", expanded=True
      ):
        for idx, row in comprados.iterrows():
          if not st.checkbox(
              f"~~{row['producto']} ({row['cantidad']})~~",
              value=True,
              key=f"unchk_{lista_activa}_{idx}",
          ):
            todas_listas_df.at[idx, "en_carrito"] = False
            guardar_todas_listas(todas_listas_df)
            st.rerun()

        st.divider()
        if st.button(
            "🏁 Finalizar compra (Borrar tachados de esta lista)",
            type="primary",
            width="stretch",
        ):
          condicion_mantener = ~(
              (todas_listas_df["nombre_lista"] == lista_activa)
              & (todas_listas_df["en_carrito"])
          )
          nueva_total = todas_listas_df[condicion_mantener].reset_index(
              drop=True
          )
          guardar_todas_listas(nueva_total)
          st.rerun()

with tab_preparar:
  st.subheader(f"⚡ Añadir a '{lista_activa}'")
  opciones_desplegable = ["Selecciona un producto habitual..."]
  mapa_catalogo = {}

  if not catalogo_df.empty:
    cat_ordenado = catalogo_df.sort_values(
        by=["categoria", "veces_comprado", "producto"],
        ascending=[True, False, True],
    )
    for _, row in cat_ordenado.iterrows():
      etiqueta = (
          f"[{row['categoria']}] {row['producto']} (x{row['veces_comprado']})"
      )
      opciones_desplegable.append(etiqueta)
      mapa_catalogo[etiqueta] = (row["producto"], row["categoria"])

  col_sel, col_cant, col_btn = st.columns([3, 1, 1])
  seleccion = col_sel.selectbox(
      "Historial", opciones_desplegable, label_visibility="collapsed"
  )
  cant_rapida = col_cant.text_input(
      "Cant.", value="1", label_visibility="collapsed"
  )
  if col_btn.button("➕", width="stretch", type="primary"):
    if seleccion != "Selecciona un producto habitual...":
      prod_pre, cat_pre = mapa_catalogo[seleccion]
      anadir_producto(prod_pre, cat_pre, cant_rapida, lista_activa)
      st.rerun()

  with st.expander("🆕 Añadir producto nuevo o crear categoría"):
    categorias_existentes = sorted(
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
                ]
            )
        )
    )
    with st.form("form_nuevo", clear_on_submit=True):
      c1, c2 = st.columns([2, 1])
      prod_nuevo = c1.text_input(
          "Producto nuevo", placeholder="Ej. Detergente"
      )
      cant_nueva = c2.text_input("Cantidad", value="1")

      c3, c4 = st.columns(2)
      cat_select = c3.selectbox("Categoría", categorias_existentes)
      cat_nueva = c4.text_input(
          "O nueva categoría", placeholder="Ej. Congelados"
      )

      if st.form_submit_button("Guardar y añadir", width="stretch"):
        if prod_nuevo.strip():
          cat_final = cat_nueva.strip() if cat_nueva.strip() else cat_select
          anadir_producto(prod_nuevo, cat_final, cant_nueva, lista_activa)
          st.rerun()

  with st.expander("🔄 Cargar habituales o vaciar esta lista"):
    ca, cb = st.columns(2)
    if ca.button("✨ Cargar Top 15 habituales", width="stretch"):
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
        actual_combinada = pd.concat([lista_df, nuevos]).drop_duplicates(
            subset=["producto"]
        )
        nueva_total = pd.concat(
            [otras_listas, actual_combinada], ignore_index=True
        )
        guardar_todas_listas(nueva_total)
        st.rerun()
    if cb.button(f"🗑️ Vaciar '{lista_activa}'", width="stretch"):
      otras_listas = todas_listas_df[
          todas_listas_df["nombre_lista"] != lista_activa
      ].reset_index(drop=True)
      guardar_todas_listas(otras_listas)
      st.rerun()

  st.divider()
  st.subheader(f"✏️ Editar '{lista_activa}'")
  if not lista_df.empty:
    lista_ordenada = lista_df.sort_values(
        by=["categoria", "producto"]
    ).reset_index(drop=True)
    edited_df = st.data_editor(
        lista_ordenada[["categoria", "producto", "cantidad", "en_carrito"]],
        num_rows="dynamic",
        width="stretch",
        key=f"editor_lista_{lista_activa}",
    )
    if st.button("💾 Guardar cambios de edición", width="stretch"):
      edited_df["nombre_lista"] = lista_activa
      otras_listas = todas_listas_df[
          todas_listas_df["nombre_lista"] != lista_activa
      ]
      nueva_total = pd.concat(
          [otras_listas, edited_df[COLS_LISTA]], ignore_index=True
      )
      guardar_todas_listas(nueva_total)
      st.toast("¡Lista actualizada!", icon="✅")
      st.rerun()
  else:
    st.caption("No hay productos en esta lista todavía.")

with tab_catalogo:
  st.subheader("⚙️ Gestionar historial y categorías")
  st.caption(
      "Edita nombres, categorías o frecuencias directamente en la tabla."
  )
  if not catalogo_df.empty:
    cat_editado = st.data_editor(
        catalogo_df.sort_values(by=["categoria", "producto"]).reset_index(
            drop=True
        ),
        num_rows="dynamic",
        width="stretch",
        key="editor_catalogo",
    )
    if st.button("💾 Guardar cambios en catálogo", width="stretch"):
      guardar_catalogo(cat_editado)
      st.toast("¡Catálogo guardado!", icon="✅")
      st.rerun()
  else:
    st.info("Tu catálogo crecerá automáticamente conforme añadas productos.")
