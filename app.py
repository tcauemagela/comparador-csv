import streamlit as st
import pandas as pd
from io import StringIO

st.set_page_config(page_title="Comparador de CSVs", layout="wide")

st.title("Comparador de Arquivos CSV")
st.markdown("Compare arquivos CSV entre dois grupos diferentes")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Grupo A")
    arquivos_a = st.file_uploader(
        "Arraste os CSVs do Grupo A",
        type=['csv'],
        accept_multiple_files=True,
        key="grupo_a"
    )

with col2:
    st.subheader("Grupo B")
    arquivos_b = st.file_uploader(
        "Arraste os CSVs do Grupo B",
        type=['csv'],
        accept_multiple_files=True,
        key="grupo_b"
    )


def ler_csv(arquivo):
    """Lê um arquivo CSV com diferentes encodings"""
    try:
        arquivo.seek(0)
        return pd.read_csv(arquivo, encoding='utf-8')
    except:
        try:
            arquivo.seek(0)
            return pd.read_csv(arquivo, encoding='latin-1')
        except Exception as e:
            return None


def comparar_dataframes(df1, df2):
    """Compara dois DataFrames e retorna as diferenças"""
    resultado = {
        "colunas_iguais": False,
        "linhas_iguais": False,
        "dados_iguais": False,
        "colunas_apenas_df1": [],
        "colunas_apenas_df2": [],
        "diff_linhas": 0,
        "detalhes": []
    }

    # Comparar colunas
    colunas_df1 = set(df1.columns)
    colunas_df2 = set(df2.columns)

    resultado["colunas_apenas_df1"] = list(colunas_df1 - colunas_df2)
    resultado["colunas_apenas_df2"] = list(colunas_df2 - colunas_df1)
    resultado["colunas_iguais"] = colunas_df1 == colunas_df2

    # Comparar quantidade de linhas
    resultado["linhas_iguais"] = len(df1) == len(df2)
    resultado["diff_linhas"] = len(df1) - len(df2)

    # Comparar dados (apenas se estrutura for igual)
    if resultado["colunas_iguais"] and resultado["linhas_iguais"]:
        try:
            # Resetar índices para comparação
            df1_reset = df1.reset_index(drop=True)
            df2_reset = df2.reset_index(drop=True)

            # Ordenar colunas igualmente
            df1_sorted = df1_reset[sorted(df1_reset.columns)]
            df2_sorted = df2_reset[sorted(df2_reset.columns)]

            resultado["dados_iguais"] = df1_sorted.equals(df2_sorted)

            if not resultado["dados_iguais"]:
                # Encontrar diferenças célula por célula
                diff_count = 0
                for col in df1_sorted.columns:
                    for idx in range(len(df1_sorted)):
                        val1 = df1_sorted.loc[idx, col]
                        val2 = df2_sorted.loc[idx, col]
                        if pd.isna(val1) and pd.isna(val2):
                            continue
                        if val1 != val2:
                            diff_count += 1
                            if len(resultado["detalhes"]) < 10:
                                resultado["detalhes"].append({
                                    "linha": idx + 1,
                                    "coluna": col,
                                    "valor_A": val1,
                                    "valor_B": val2
                                })
                resultado["total_diferencas"] = diff_count
        except Exception as e:
            resultado["erro_comparacao"] = str(e)

    return resultado


if st.button("Comparar Arquivos", type="primary"):
    if not arquivos_a or not arquivos_b:
        st.error("Por favor, faça upload de arquivos CSV nos dois grupos.")
    else:
        # Criar dicionários com nome do arquivo -> arquivo
        dict_a = {f.name: f for f in arquivos_a}
        dict_b = {f.name: f for f in arquivos_b}

        nomes_a = set(dict_a.keys())
        nomes_b = set(dict_b.keys())

        st.markdown("---")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("CSVs no Grupo A", len(nomes_a))
        with col2:
            st.metric("CSVs no Grupo B", len(nomes_b))
        with col3:
            arquivos_comuns = nomes_a & nomes_b
            st.metric("Arquivos em comum", len(arquivos_comuns))

        # Arquivos apenas em A
        apenas_a = nomes_a - nomes_b
        if apenas_a:
            st.warning(f"Arquivos apenas no Grupo A: {', '.join(sorted(apenas_a))}")

        # Arquivos apenas em B
        apenas_b = nomes_b - nomes_a
        if apenas_b:
            st.warning(f"Arquivos apenas no Grupo B: {', '.join(sorted(apenas_b))}")

        st.markdown("---")
        st.subheader("Resultado da Comparação")

        if not arquivos_comuns:
            st.info("Nenhum arquivo CSV com nome igual nos dois grupos.")
        else:
            resultados = []

            for nome_arquivo in sorted(arquivos_comuns):
                df_a = ler_csv(dict_a[nome_arquivo])
                if df_a is None:
                    st.error(f"Erro ao ler {nome_arquivo} do Grupo A")
                    continue

                df_b = ler_csv(dict_b[nome_arquivo])
                if df_b is None:
                    st.error(f"Erro ao ler {nome_arquivo} do Grupo B")
                    continue

                resultado = comparar_dataframes(df_a, df_b)
                resultado["arquivo"] = nome_arquivo
                resultado["linhas_a"] = len(df_a)
                resultado["linhas_b"] = len(df_b)
                resultado["colunas_a"] = len(df_a.columns)
                resultado["colunas_b"] = len(df_b.columns)
                resultados.append(resultado)

            # Exibir resultados
            for res in resultados:
                if res["colunas_iguais"] and res["linhas_iguais"] and res.get("dados_iguais", False):
                    status = "IDENTICO"
                    icon = ":white_check_mark:"
                else:
                    status = "DIFERENTE"
                    icon = ":x:"

                with st.expander(f"{icon} {status} - {res['arquivo']}", expanded=not res.get("dados_iguais", False)):
                    col1, col2 = st.columns(2)

                    with col1:
                        st.markdown("**Grupo A:**")
                        st.write(f"- Linhas: {res['linhas_a']}")
                        st.write(f"- Colunas: {res['colunas_a']}")

                    with col2:
                        st.markdown("**Grupo B:**")
                        st.write(f"- Linhas: {res['linhas_b']}")
                        st.write(f"- Colunas: {res['colunas_b']}")

                    if not res["colunas_iguais"]:
                        if res["colunas_apenas_df1"]:
                            st.warning(f"Colunas apenas em A: {res['colunas_apenas_df1']}")
                        if res["colunas_apenas_df2"]:
                            st.warning(f"Colunas apenas em B: {res['colunas_apenas_df2']}")

                    if not res["linhas_iguais"]:
                        diff = res["diff_linhas"]
                        if diff > 0:
                            st.info(f"Grupo A tem {diff} linhas a mais")
                        else:
                            st.info(f"Grupo B tem {abs(diff)} linhas a mais")

                    if res.get("detalhes"):
                        st.markdown("**Primeiras diferenças encontradas:**")
                        diff_df = pd.DataFrame(res["detalhes"])
                        st.dataframe(diff_df, use_container_width=True)
                        if res.get("total_diferencas", 0) > 10:
                            st.info(f"Total de células diferentes: {res['total_diferencas']}")

            # Resumo final
            st.markdown("---")
            st.subheader("Resumo")

            identicos = sum(1 for r in resultados if r.get("dados_iguais", False))
            diferentes = len(resultados) - identicos

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Arquivos Identicos", identicos)
            with col2:
                st.metric("Arquivos Diferentes", diferentes)
