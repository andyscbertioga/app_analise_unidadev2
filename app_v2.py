import streamlit as st
import pandas as pd

# Configuração da página
st.set_page_config(page_title="Gestão de Ocupação e Tipos", layout="wide")

st.title("📊 Monitor de Ocupação e Fluxo de Pessoas")
st.markdown("""
Esta ferramenta realiza a contagem única por unidade e detalha o perfil das pessoas presentes.
""")

# Upload do arquivo
uploaded_file = st.file_uploader("Carregue a planilha de acessos (CSV)", type="csv")

if uploaded_file is not None:
    try:
        # 1. Carregamento dos dados
        df = pd.read_csv(uploaded_file)
        
        # Tratamento de tempo
        df['Timestamp'] = pd.to_datetime(df['Data'] + ' ' + df['Hora'], dayfirst=True)
        
        # Filtro: Apenas entradas e saídas que definem presença
        status_validos = ['Entrada autorizada', 'Saída autorizada']
        df_log = df[df['Situação'].isin(status_validos)].copy()
        
        # 2. Identificar o estado atual de CADA PESSOA
        # Ordenamos do mais recente para o mais antigo
        df_log = df_log.sort_values(by='Timestamp', ascending=False)
        # Pegamos o último evento de cada pessoa em cada unidade
        ultimo_evento_pessoa = df_log.drop_duplicates(subset=['Unidades', 'Pessoa'], keep='first')
        
        # 3. Lógica de Ocupação das Unidades (Contagem Única)
        # Uma unidade está ocupada se houver PELO MENOS UMA pessoa nela com "Entrada autorizada"
        def verificar_unidade(group):
            if any(group['Situação'] == 'Entrada autorizada'):
                return "🔴 Ocupada"
            return "🟢 Não Ocupada"

        status_unidades = ultimo_evento_pessoa.groupby('Unidades').apply(verificar_unidade).reset_index()
        status_unidades.columns = ['Unidade', 'Situação Atual']

        # 4. Contagem por TIPO (Moradores, Visitantes, Prestadores que estão DENTRO)
        pessoas_dentro = ultimo_evento_pessoa[ultimo_evento_pessoa['Situação'] == 'Entrada autorizada']
        contagem_tipos = pessoas_dentro['Tipo'].value_counts()

        # --- Interface Visual (Browser) ---

        # Bloco 1: Métricas de Unidades
        st.subheader("🏠 Resumo de Unidades")
        col_u1, col_u2, col_u3 = st.columns(3)
        total_unid = len(status_unidades)
        unid_ocupadas = len(status_unidades[status_unidades['Situação Atual'] == "🔴 Ocupada"])
        
        col_u1.metric("Total de Unidades", total_unid)
        col_u2.metric("Unidades com Pessoas", unid_ocupadas)
        col_u3.metric("Unidades Vazias", total_unid - unid_ocupadas)

        st.divider()

        # Bloco 2: Contadores por TIPO (Pessoas Presentes)
        st.subheader("👥 Pessoas Presentes por Tipo")
        if not pessoas_dentro.empty:
            # Cria colunas dinâmicas baseadas nos tipos encontrados na planilha
            cols_tipo = st.columns(len(contagem_tipos))
            for i, (tipo, total) in enumerate(contagem_tipos.items()):
                cols_tipo[i].metric(f"{tipo}", f"{total} pessoa(s)")
        else:
            st.write("Ninguém presente no momento.")

        st.divider()

        # Bloco 3: Tabela Detalhada
        st.subheader("📋 Detalhamento por Unidade")
        
        # Pegamos o detalhe do último acesso de cada unidade para a tabela
        detalhes = ultimo_evento_pessoa.drop_duplicates(subset='Unidades', keep='first')
        tabela_final = pd.merge(status_unidades, detalhes[['Unidades', 'Tipo', 'Pessoa', 'Data', 'Hora']], 
                                left_on='Unidade', right_on='Unidades').drop(columns=['Unidades'])
        
        tabela_final.columns = ['Unidade', 'Situação', 'Tipo (Último)', 'Última Pessoa', 'Data', 'Hora']
        
        st.dataframe(tabela_final.sort_values(by='Unidade'), use_container_width=True, hide_index=True)

        # Exportação
        csv = tabela_final.to_csv(index=False).encode('utf-8-sig')
        st.download_button("📥 Baixar Relatório", csv, "status_ocupacao.csv", "text/csv")

    except Exception as e:
        st.error(f"Erro ao processar arquivo: {e}")
else:
    st.info("Aguardando planilha CSV...")