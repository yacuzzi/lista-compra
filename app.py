import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="Compra Familiar", page_icon="🛒", layout="centered")

# Estilos CSS ligeros para mejorar botones y lectura en móvil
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

def cargar_datos():
  lista = conn.read(worksheet="ListaActual", ttl=0).dropna(how="all")
  catalogo = conn.read(worksheet="Catalogo", ttl=0).dropna(how="all")

  if not lista.empty:
    lista["en_carrito"] = lista["en_carrito"].astype(bool)
  else:
    lista = pd.DataFrame(
        columns=["producto", "categoria", "cantidad", "en_carrito"]
    )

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
  return lista, catalogo

def guardar_lista(df):
  conn.update(worksheet="ListaActual", data=df)

def guardar_catalogo(df):
  conn.update(worksheet="Catalogo", data=df)

def añadir_producto(prod, cat, cant, lista_df, catalogo_df):
  prod_final = prod.strip().capitalize()
  cat_final = cat.strip().capitalize()

  # Si ya está en la lista actual y no está tachado, avisar o sumar; aquí lo añadimos
  nuevo_row = pd.DataFrame([{
      "producto": prod_final,
      "categoria": cat_final,
      "cantidad": cant,
      "en_carrito": False,
  }])
  lista_df = pd.concat([lista_df, nuevo_row], ignore_index=True)
  guardar_lista(lista_df)

  if prod_final in catalogo_df["producto"].values:
    catalogo_df.loc[
        catalogo_df["producto"] == prod_final, "veces_comprado"
    ] += 1
    catalogo_df.loc[catalogo_df["producto"] == prod_final, "categoria"] = (
        cat_final
    )
  else:
    nuevo_cat = pd.DataFrame([{
        "producto": prod_final,
        "categoria": cat_final,
        "veces_comprado": 1,
    }])
    catalogo_df = pd.concat([catalogo_df, nuevo_cat], ignore_index=True)
  guardar_catalogo(catalogo_df)

lista_df, catalogo_df = cargar_datos()

st.title("🛒 Compra Familiar")

# Pestañas superiores estilo app móvil
tab_comprar, tab_preparar, tab_catalogo = st.tabs(
    ["🛍️ Comprando", "📝 Preparar Lista", "⚙️ Catálogo"]
)

# ==========================================
# PESTAÑA 1: COMPRANDO (Vista principal en el súper)
# ==========================================
with tab_comprar:
  if lista_df.empty:
    st.info("Tu lista está vacía. Ve a **📝 Preparar Lista** para añadir cosas.")
  else:
    pendientes = lista_df[~lista_df["en_carrito"]]
    comprados = lista_df[lista_df["en_carrito"]]

    # Resumen visual arriba
    m1, m2, m3 = st.columns(3)
    m1.metric("Pendientes", len(pendientes))
    m2.metric("En carrito", len(comprados))
    m3.metric("Total", len(lista_df))

    st.progress(len(comprados) / len(lista_df))
    st.divider()

    if pendientes.empty:
      st.success("🎉 ¡Ya tienes todo en el carrito!")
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
                key=f"chk_{idx}",
            ):
              lista_df.at[idx, "en_carrito"] = True
              guardar_lista(lista_df)
              st.rerun()

    if not comprados.empty:
      with st.expander(
          f"✅ Ya en el carrito ({len(comprados)})", expanded=True
      ):
        for idx, row in comprados.iterrows():
          if not st.checkbox(
              f"~~{row['producto']} ({row['cantidad']})~~",
              value=True,
              key=f"unchk_{idx}",
          ):
            lista_df.at[idx, "en_carrito"] = False
            guardar_lista(lista_df)
            st.rerun()

        st.divider()
        if st.button(
            "🏁 Finalizar compra (Borrar tachados)",
            type="primary",
            width="stretch",
        ):
          lista_df = lista_df[~lista_df["en_carrito"]].reset_index(drop=True)
          guardar_lista(lista_df)
          st.rerun()

# ==========================================
# PESTAÑA 2: PREPARAR LISTA
# ==========================================
with tab_preparar:
  # Añadir rápido desde historial (1 toque)
  st.subheader("⚡ Añadir desde habituales")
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
      añadir_producto(prod_pre, cat_pre, cant_rapida, lista_df, catalogo_df)
      st.rerun()

  # Añadir producto nuevo
  with st.expander("🆕 Añadir producto nuevo o crear categoría"):
    categorias_existentes = sorted(
        list(
            set(
                catalogo_df["categoria"].dropna().tolist()
                + lista_df["categoria"].dropna().tolist()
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
          añadir_producto(
              prod_nuevo, cat_final, cant_nueva, lista_df, catalogo_df
          )
          st.rerun()

  # Acciones masivas
  with st.expander("🔄 Generar lista automática o vaciar"):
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
        })
        lista_df = (
            pd.concat([lista_df, nuevos])
            .drop_duplicates(subset=["producto"])
            .reset_index(drop=True)
        )
        guardar_lista(lista_df)
        st.rerun()
    if cb.button("🗑️ Vaciar toda la lista", width="stretch"):
      lista_df = pd.DataFrame(
          columns=["producto", "categoria", "cantidad", "en_carrito"]
      )
      guardar_lista(lista_df)
      st.rerun()

  st.divider()
  st.subheader("✏️ Editar lista actual")
  if not lista_df.empty:
    lista_ordenada = lista_df.sort_values(
        by=["categoria", "producto"]
    ).reset_index(drop=True)
    edited_df = st.data_editor(
        lista_ordenada[["categoria", "producto", "cantidad", "en_carrito"]],
        num_rows="dynamic",
        width="stretch",
        key="editor_lista",
    )
    if st.button("💾 Guardar cambios de edición", width="stretch"):
      guardar_lista(edited_df)
      st.toast("¡Lista actualizada!", icon="✅")
      st.rerun()
  else:
    st.caption("No hay productos en la lista todavía.")

# ==========================================
# PESTAÑA 3: CATÁLOGO
# ==========================================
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
