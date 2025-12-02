import streamlit as st
import pandas as pd
import os
from pathlib import Path

st.set_page_config(page_title="Comparador de CSVs", layout="wide")

st.title("Comparador de Arquivos CSV")
st.markdown("Compare arquivos CSV entre duas pastas diferentes")

col1, col2 = st.columns(2)

with col1:
    pasta_x = st.text_input("Caminho da Pasta X:", placeholder="C:\\caminho\\pasta_x")

with col2:
    pasta_y = st.text_input("Caminho da Pasta Y:", placeholder="C:\\caminho\\pasta_y")


def listar_csvs(pasta):
    """Lista todos os arquivos CSV em uma pasta"""
    if not pasta or not os.path.exists(pasta):
        return []
    return [f for f in os.listdir(pasta) if f.lower().endswith('.csv')]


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
                                    "valor_x": val1,
                                    "valor_y": val2
                                })
                resultado["total_diferencas"] = diff_count
        except Exception as e:
            resultado["erro_comparacao"] = str(e)

    return resultado


if st.button("Comparar Pastas", type="primary"):
    if not pasta_x or not pasta_y:
        st.error("Por favor, informe os caminhos das duas pastas.")
    elif not os.path.exists(pasta_x):
        st.error(f"Pasta X não encontrada: {pasta_x}")
    elif not os.path.exists(pasta_y):
        st.error(f"Pasta Y não encontrada: {pasta_y}")
    else:
        csvs_x = listar_csvs(pasta_x)
        csvs_y = listar_csvs(pasta_y)

        st.markdown("---")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("CSVs na Pasta X", len(csvs_x))
        with col2:
            st.metric("CSVs na Pasta Y", len(csvs_y))
        with col3:
            arquivos_comuns = set(csvs_x) & set(csvs_y)
            st.metric("Arquivos em comum", len(arquivos_comuns))

        # Arquivos apenas em X
        apenas_x = set(csvs_x) - set(csvs_y)
        if apenas_x:
            st.warning(f"Arquivos apenas na Pasta X: {', '.join(apenas_x)}")

        # Arquivos apenas em Y
        apenas_y = set(csvs_y) - set(csvs_x)
        if apenas_y:
            st.warning(f"Arquivos apenas na Pasta Y: {', '.join(apenas_y)}")

        st.markdown("---")
        st.subheader("Resultado da Comparação")

        if not arquivos_comuns:
            st.info("Nenhum arquivo CSV com nome igual nas duas pastas.")
        else:
            resultados = []

            for arquivo in sorted(arquivos_comuns):
                caminho_x = os.path.join(pasta_x, arquivo)
                caminho_y = os.path.join(pasta_y, arquivo)

                try:
                    df_x = pd.read_csv(caminho_x, encoding='utf-8')
                except:
                    try:
                        df_x = pd.read_csv(caminho_x, encoding='latin-1')
                    except Exception as e:
                        st.error(f"Erro ao ler {arquivo} da Pasta X: {e}")
                        continue

                try:
                    df_y = pd.read_csv(caminho_y, encoding='utf-8')
                except:
                    try:
                        df_y = pd.read_csv(caminho_y, encoding='latin-1')
                    except Exception as e:
                        st.error(f"Erro ao ler {arquivo} da Pasta Y: {e}")
                        continue

                resultado = comparar_dataframes(df_x, df_y)
                resultado["arquivo"] = arquivo
                resultado["linhas_x"] = len(df_x)
                resultado["linhas_y"] = len(df_y)
                resultado["colunas_x"] = len(df_x.columns)
                resultado["colunas_y"] = len(df_y.columns)
                resultados.append(resultado)

            # Exibir resultados
            for res in resultados:
                if res["colunas_iguais"] and res["linhas_iguais"] and res.get("dados_iguais", False):
                    status = "✅ IDÊNTICO"
                    color = "green"
                else:
                    status = "❌ DIFERENTE"
                    color = "red"

                with st.expander(f"{status} - {res['arquivo']}", expanded=not res.get("dados_iguais", False)):
                    col1, col2 = st.columns(2)

                    with col1:
                        st.markdown("**Pasta X:**")
                        st.write(f"- Linhas: {res['linhas_x']}")
                        st.write(f"- Colunas: {res['colunas_x']}")

                    with col2:
                        st.markdown("**Pasta Y:**")
                        st.write(f"- Linhas: {res['linhas_y']}")
                        st.write(f"- Colunas: {res['colunas_y']}")

                    if not res["colunas_iguais"]:
                        if res["colunas_apenas_df1"]:
                            st.warning(f"Colunas apenas em X: {res['colunas_apenas_df1']}")
                        if res["colunas_apenas_df2"]:
                            st.warning(f"Colunas apenas em Y: {res['colunas_apenas_df2']}")

                    if not res["linhas_iguais"]:
                        diff = res["diff_linhas"]
                        if diff > 0:
                            st.info(f"Pasta X tem {diff} linhas a mais")
                        else:
                            st.info(f"Pasta Y tem {abs(diff)} linhas a mais")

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
                st.metric("Arquivos Idênticos", identicos)
            with col2:
                st.metric("Arquivos Diferentes", diferentes)
