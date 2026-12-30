import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="Compra Familiar", page_icon="🛒", layout="centered")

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


lista_df, catalogo_df = cargar_datos()

st.title("🛒 Compra Familiar")

modo = st.radio(
    "Modo de uso:",
    ["📝 Preparar Lista", "🛍️ Comprando (en el súper)", "⚙️ Catálogo"],
    horizontal=True,
)

st.divider()

# ==========================================
# MODO 1: PREPARAR LISTA
# ==========================================
if modo == "📝 Preparar Lista":

  with st.expander("⚡ Opciones rápidas (Lista previa / Empezar de cero)"):
    col_a, col_b = st.columns(2)
    with col_a:
      if st.button("✨ Cargar top habituales", use_container_width=True):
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
        else:
          st.info("Aún no tienes historial suficiente.")
    with col_b:
      if st.button("🗑️ Vaciar lista (Desde cero)", use_container_width=True):
        lista_df = pd.DataFrame(
            columns=["producto", "categoria", "cantidad", "en_carrito"]
        )
        guardar_lista(lista_df)
        st.rerun()

  st.subheader("Añadir a la lista")

  # Desplegable inteligente ordenado por categoría -> frecuencia -> alfabético
  opciones_desplegable = ["➕ Escribir producto nuevo..."]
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

  seleccion = st.selectbox(
      "Busca en tu historial (ordenado por categoría y frecuencia):",
      opciones_desplegable,
  )

  categorias_existentes = sorted(
      list(
          set(
              catalogo_df["categoria"].dropna().tolist()
              + lista_df["categoria"].dropna().tolist()
              + ["Frutería", "Lácteos", "Limpieza", "Despensa", "Carnicería"]
          )
      )
  )

  with st.form("form_añadir", clear_on_submit=True):
    c1, c2 = st.columns([2, 1])

    if seleccion == "➕ Escribir producto nuevo...":
      prod_input = c1.text_input("Nombre del producto", placeholder="Ej. Leche")
      cat_default_idx = 0
    else:
      prod_pre, cat_pre = mapa_catalogo[seleccion]
      prod_input = c1.text_input("Nombre del producto", value=prod_pre)
      cat_default_idx = (
          categorias_existentes.index(cat_pre)
          if cat_pre in categorias_existentes
          else 0
      )

    cant_input = c2.text_input("Cantidad", value="1")

    c3, c4 = st.columns(2)
    cat_select = c3.selectbox(
        "Categoría", categorias_existentes, index=cat_default_idx
    )
    cat_nueva = c4.text_input(
        "O nueva categoría", placeholder="Ej. Congelados"
    )

    if st.form_submit_button("Añadir a la lista", use_container_width=True):
      if prod_input.strip():
        cat_final = (
            cat_nueva.strip().capitalize() if cat_nueva.strip() else cat_select
        )
        prod_final = prod_input.strip().capitalize()

        nuevo_row = pd.DataFrame([{
            "producto": prod_final,
            "categoria": cat_final,
            "cantidad": cant_input,
            "en_carrito": False,
        }])
        lista_df = pd.concat([lista_df, nuevo_row], ignore_index=True)
        guardar_lista(lista_df)

        if prod_final in catalogo_df["producto"].values:
          catalogo_df.loc[
              catalogo_df["producto"] == prod_final, "veces_comprado"
          ] += 1
          catalogo_df.loc[
              catalogo_df["producto"] == prod_final, "categoria"
          ] = cat_final
        else:
          nuevo_cat = pd.DataFrame([{
              "producto": prod_final,
              "categoria": cat_final,
              "veces_comprado": 1,
          }])
          catalogo_df = pd.concat([catalogo_df, nuevo_cat], ignore_index=True)
        guardar_catalogo(catalogo_df)
        st.rerun()

  st.subheader("Lista actual (Editable)")
  if not lista_df.empty:
    lista_ordenada = lista_df.sort_values(
        by=["categoria", "producto"]
    ).reset_index(drop=True)
    edited_df = st.data_editor(
        lista_ordenada[["categoria", "producto", "cantidad", "en_carrito"]],
        num_rows="dynamic",
        use_container_width=True,
        key="editor_lista",
    )
    if st.button("💾 Guardar cambios de la lista"):
      guardar_lista(edited_df)
      st.success("Cambios guardados")
      st.rerun()
  else:
    st.info("La lista está vacía.")

# ==========================================
# MODO 2: COMPRANDO (En el supermercado)
# ==========================================
elif modo == "🛍️ Comprando (en el súper)":
  if lista_df.empty:
    st.info("No hay productos en la lista.")
  else:
    pendientes = lista_df[~lista_df["en_carrito"]]
    comprados = lista_df[lista_df["en_carrito"]]

    st.progress(
        len(comprados) / len(lista_df),
        text=f"En el carrito: {len(comprados)} de {len(lista_df)}",
    )

    for cat in sorted(pendientes["categoria"].unique()):
      st.markdown(f"### 📂 {cat}")
      items_cat = pendientes[pendientes["categoria"] == cat].sort_values(
          by="producto"
      )
      for idx, row in items_cat.iterrows():
        if st.checkbox(
            f"**{row['producto']}** ({row['cantidad']})",
            value=False,
            key=f"chk_{idx}",
        ):
          lista_df.at[idx, "en_carrito"] = True
          guardar_lista(lista_df)
          st.rerun()

    if not comprados.empty:
      st.divider()
      st.markdown("### ✅ Ya en el carrito")
      for idx, row in comprados.iterrows():
        if not st.checkbox(
            f"~~{row['producto']} ({row['cantidad']})~~",
            value=True,
            key=f"unchk_{idx}",
        ):
          lista_df.at[idx, "en_carrito"] = False
          guardar_lista(lista_df)
          st.rerun()

      if st.button("🏁 Finalizar compra (Limpiar tachados)"):
        lista_df = lista_df[~lista_df["en_carrito"]].reset_index(drop=True)
        guardar_lista(lista_df)
        st.rerun()

# ==========================================
# MODO 3: EDITAR CATÁLOGO Y CATEGORÍAS
# ==========================================
else:
  st.subheader("⚙️ Editar historial y categorías")
  st.caption(
      "Modifica aquí los nombres, categorías o frecuencias de tus productos"
      " guardados."
  )
  if not catalogo_df.empty:
    cat_editado = st.data_editor(
        catalogo_df.sort_values(by=["categoria", "producto"]).reset_index(
            drop=True
        ),
        num_rows="dynamic",
        use_container_width=True,
        key="editor_catalogo",
    )
    if st.button("💾 Guardar cambios en catálogo"):
      guardar_catalogo(cat_editado)
      st.success("Catálogo actualizado")
      st.rerun()
  else:
    st.info(
        "El catálogo se irá llenando automáticamente según añadas productos."
    )
