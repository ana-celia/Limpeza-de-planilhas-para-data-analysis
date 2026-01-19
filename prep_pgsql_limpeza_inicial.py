import pandas as pd
import numpy as np
from pathlib import Path
import re
import unicodedata
import csv

# --- CONFIGURAÇÕES ---
ARQUIVO_ENTRADA = 'tab_orig_col_iniciais_remov.csv'  # Nome do seu arquivo CSV
PASTA_BASE = '/Users/anaceliabaiaaraujo/Documents/TCC de tads'  # Atualize seu caminho
ENCODING = 'utf-8'  # Ou 'latin-1' se tiver problemas

# Mapeamento dos nomes das colunas do seu CSV para os nomes do script do TCC
# Vamos remover acentos dos nomes das colunas também
MAPEAMENTO_COLUNAS = {
    '#': 'id',
    'Ano Letivo de Previsão de Conclusão': 'ano_prev_conc',
    'Ano de Conclusão': 'ano_conc',
    'Ano de Ingresso': 'ano_ingresso',
    'Data da defesa do TCC': 'data_defesa_tcc',
    'Data de Integralização': 'data_integr',
    'I.R.A.': 'ira',
    'Renda Per Capita': 'renda_per_cpta',
    'Forma de Ingresso': 'forma_ingresso',
    'Sexo': 'sexo',
    'Situação no Curso': 'situacao_curso',
    'Situação no Período': 'situacao_periodo',
    'Etnia/Raça': 'raca',
    'Turno': 'turno',
    'Cidade': 'cidade',
    'Estado': 'estado',
    'Município de Residência (Código IBGE)': 'mun_resid_ibge',
    'Naturalidade (Código IBGE)': 'naturalid_ibge',
    'País de Origem': 'pais_origem',
    'Período de Ingresso': 'periodo_ingres'
}

def detectar_delimitador(caminho_arquivo, encoding='utf-8'):
    """
    Detecta automaticamente o delimitador usado em um arquivo CSV
    Tenta os delimitadores mais comuns: ',', ';', '\t', '|'
    """
    delimitadores = [',', ';', '\t', '|']
    melhor_delimitador = ','
    melhor_contagem = 0
    
    with open(caminho_arquivo, 'r', encoding=encoding) as f:
        # Ler as primeiras 5 linhas para análise
        linhas = []
        for _ in range(5):
            linha = f.readline()
            if not linha:
                break
            linhas.append(linha)
        
        # Se não conseguiu ler linhas, retorna o padrão
        if not linhas:
            return ','
        
        # Testar cada delimitador
        for delimitador in delimitadores:
            try:
                # Contar ocorrências do delimitador na primeira linha (cabeçalho)
                contagem = linhas[0].count(delimitador)
                
                # Verificar consistência nas outras linhas
                consistente = True
                for i, linha in enumerate(linhas[1:]):
                    if i >= 4:  # Analisar apenas algumas linhas
                        break
                    if linha.count(delimitador) != contagem and linha.count(delimitador) > 0:
                        consistente = False
                        break
                
                # Escolher o delimitador com mais ocorrências e consistente
                if consistente and contagem > melhor_contagem:
                    melhor_contagem = contagem
                    melhor_delimitador = delimitador
            except:
                continue
    
    print(f"Delimitador detectado: '{melhor_delimitador}' (contagem: {melhor_contagem})")
    return melhor_delimitador

def ler_arquivo_com_delimitador_automatico(caminho_arquivo, encoding='utf-8'):
    """
    Lê um arquivo CSV detectando automaticamente o delimitador
    """
    delimitador = detectar_delimitador(caminho_arquivo, encoding)
    
    try:
        df = pd.read_csv(caminho_arquivo, delimiter=delimitador, encoding=encoding, 
                         engine='python', on_bad_lines='warn')
        print(f"Arquivo lido com sucesso usando delimitador: '{delimitador}'")
        return df, delimitador
    except Exception as e:
        print(f"Erro ao ler com delimitador '{delimitador}': {e}")
        print("Tentando ler sem delimitador específico...")
        try:
            df = pd.read_csv(caminho_arquivo, encoding=encoding, engine='python', 
                           on_bad_lines='warn')
            return df, None
        except Exception as e2:
            print(f"Erro ao ler arquivo: {e2}")
            return None, None

def remover_acentos(texto):
    """Remove acentos de strings"""
    if not isinstance(texto, str):
        return texto
    texto = unicodedata.normalize('NFKD', texto)
    return ''.join(c for c in texto if not unicodedata.combining(c))

def normalizar_nome_coluna(nome_coluna):
    """Remove acentos e normaliza o nome da coluna"""
    if not isinstance(nome_coluna, str):
        return nome_coluna
    # Remover acentos
    nome_sem_acentos = remover_acentos(nome_coluna)
    # Remover espaços extras
    nome_normalizado = nome_sem_acentos.strip()
    return nome_normalizado

def limpar_e_preparar_dados():
    """Lê, limpa e prepara os dados para importação no PostgreSQL"""
    
    # Configuração dos caminhos
    pasta = Path(PASTA_BASE)
    caminho_entrada = pasta / ARQUIVO_ENTRADA
    
    # Verificar se o arquivo existe
    if not caminho_entrada.exists():
        print(f"ERRO: Arquivo não encontrado: {caminho_entrada}")
        print("Verifique se o caminho e nome do arquivo estão corretos.")
        return None, None
    
    print(f"Lendo arquivo: {caminho_entrada}")
    
    # Verificar extensão do arquivo e ler apropriadamente
    extensao = caminho_entrada.suffix.lower()
    
    if extensao == '.csv':
        # Detectar e usar delimitador automático
        df, delimitador_detectado = ler_arquivo_com_delimitador_automatico(caminho_entrada, ENCODING)
        
        if df is None:
            print("Não foi possível ler o arquivo CSV.")
            return None, None
    
    elif extensao in ['.xlsx', '.xls']:
        df = pd.read_excel(caminho_entrada)
        delimitador_detectado = None
    else:
        print(f"ERRO: Formato de arquivo não suportado: {extensao}")
        print("Use .csv, .xlsx ou .xls")
        return None, None
    
    print(f"Dimensões originais: {df.shape[0]} linhas, {df.shape[1]} colunas")
    print(f"Colunas originais: {list(df.columns)}")
    
    # Normalizar nomes das colunas (remover acentos)
    print("\nNormalizando nomes das colunas (removendo acentos)...")
    df.columns = [normalizar_nome_coluna(col) for col in df.columns]
    print(f"Colunas normalizadas: {list(df.columns)}")
    
    # Normalizar também o mapeamento de colunas
    mapeamento_normalizado = {}
    for col_orig, col_nova in MAPEAMENTO_COLUNAS.items():
        col_orig_normalizada = normalizar_nome_coluna(col_orig)
        mapeamento_normalizado[col_orig_normalizada] = col_nova
    
    # Gerar relatório inicial
    print("\n" + "="*60)
    print("RELATÓRIO INICIAL DOS DADOS (ANTES DA LIMPEZA)")
    print("="*60)
    if not df.empty and df.shape[1] > 0:
        gerar_relatorio_qualidade(df)
    else:
        print("DataFrame vazio ou sem colunas!")
        return None, None
    
    # 1. Renomear colunas conforme mapeamento
    print("\nRenomeando colunas conforme mapeamento...")
    
    # Verificar quais colunas do mapeamento existem no dataframe
    colunas_existentes = list(df.columns)
    colunas_para_renomear = {}
    
    for col_orig, col_nova in mapeamento_normalizado.items():
        if col_orig in colunas_existentes:
            colunas_para_renomear[col_orig] = col_nova
        else:
            # Verificar se há variações (com espaços extras, etc.)
            for col_existente in colunas_existentes:
                # Comparar strings normalizadas (sem espaços extras, case insensitive)
                if col_orig.strip().lower() == col_existente.strip().lower():
                    colunas_para_renomear[col_existente] = col_nova
                    print(f"  Correspondência encontrada: '{col_existente}' -> '{col_nova}'")
                    break
    
    print(f"Colunas para renomear: {colunas_para_renomear}")
    
    if colunas_para_renomear:
        df = df.rename(columns=colunas_para_renomear)
    else:
        print("ATENÇÃO: Nenhuma coluna do mapeamento foi encontrada!")
        print("Verificando correspondências parciais...")
        
        # Tentar correspondência parcial para colunas importantes
        correspondencias_parciais = {}
        for col_nova in MAPEAMENTO_COLUNAS.values():
            for col_existente in colunas_existentes:
                if col_nova.lower() in col_existente.lower() or col_existente.lower() in col_nova.lower():
                    correspondencias_parciais[col_existente] = col_nova
        
        if correspondencias_parciais:
            print(f"Correspondências parciais encontradas: {correspondencias_parciais}")
            df = df.rename(columns=correspondencias_parciais)
            colunas_para_renomear = correspondencias_parciais
    
    # 2. Remover colunas não utilizadas (se houver)
    colunas_necessarias = list(MAPEAMENTO_COLUNAS.values())
    # Mantém apenas colunas que existem no dataframe
    colunas_disponiveis = [col for col in colunas_necessarias if col in df.columns]
    
    if colunas_disponiveis:
        df = df[colunas_disponiveis]
        print(f"Mantidas {len(colunas_disponiveis)} colunas: {colunas_disponiveis}")
    else:
        print("ATENÇÃO: Nenhuma coluna do mapeamento foi encontrada no dataframe!")
        print(f"Colunas disponíveis: {list(df.columns)}")
        print("Continuando com todas as colunas disponíveis...")
    
    # 3. Tratar colunas numéricas BR (vírgula decimal) para formato internacional
    if 'renda_per_cpta' in df.columns:
        print("Convertendo renda_per_cpta para formato numérico internacional...")
        df['renda_per_cpta'] = df['renda_per_cpta'].astype(str).str.replace(',', '.')
        df['renda_per_cpta'] = pd.to_numeric(df['renda_per_cpta'], errors='coerce')
    

    if 'ira' in df.columns:
        print("Convertendo ira para formato numérico internacional...")
        # Trocar vírgula por ponto
        df['ira'] = df['ira'].astype(str).str.replace(',', '.')
        # Convertemos para numérico. O 'coerce' transformará o que ainda for erro em nulo
        df['ira'] = pd.to_numeric(df['ira'], errors='coerce')
    
    # 4. Tratar colunas de datas
    colunas_data = ['data_defesa_tcc', 'data_integr']
    for col in colunas_data:
        if col in df.columns:
            print(f"Convertendo {col} para formato data...")
            # Tentar diferentes formatos de data
            try:
                df[col] = pd.to_datetime(df[col], format='%d/%m/%Y', errors='coerce')
            except:
                try:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
                except:
                    print(f"Não foi possível converter {col} para data")
    
    # 5. Tratar colunas inteiras
    colunas_inteiro = ['ano_prev_conc', 'ano_conc', 'ano_ingresso', 'mun_resid_ibge', 
                      'naturalid_ibge', 'periodo_ingres']
    for col in colunas_inteiro:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').astype('Int64')
    
    # 6. Tratar colunas de texto - remover acentos e padronizar
    colunas_texto = ['forma_ingresso', 'sexo', 'situacao_curso', 'situacao_periodo',
                    'raca', 'turno', 'cidade', 'estado', 'pais_origem']
    
    for col in colunas_texto:
        if col in df.columns:
            # Converter para string
            df[col] = df[col].astype(str)
            # Remover acentos
            df[col] = df[col].apply(remover_acentos)
            # Capitalizar primeira letra
            df[col] = df[col].str.title()
            # Substituir valores nulos
            df[col] = df[col].replace(['Nan', 'None', 'Null', 'Na', 'N/A', 'NaN', 'nan'], None)
    
    # 7. Padronizar situação_curso conforme TCC
    # Primeiro normalizar os valores (remover acentos)
    if 'situacao_curso' in df.columns:
        df['situacao_curso'] = df['situacao_curso'].apply(remover_acentos)
    
    # Agora aplicar o mapeamento (também sem acentos)
    mapeamento_situacao = {
        'Matriculado': 'Matriculado',
        'Matricula Vinculo Institucional': 'Matrícula Vínculo Institucional',
        'Trancado': 'Trancado',
        'Formado': 'Formado',
        'Concluido': 'Formado',
        'Evasão': 'Evasão',  # Note que este tem acento no valor, mas a chave não
        'Evasao': 'Evasão',
        'Cancelado': 'Cancelado',
        'Cancelamento Compulsorio': 'Cancelamento Compulsório',
        'Jubilado': 'Jubilado',
        'Transferido Interno': 'Transferido Interno',
        'Transferido Externo': 'Transferido Externo'
    }
    
    # Criar versão do mapeamento sem acentos
    mapeamento_sem_acentos = {}
    for chave, valor in mapeamento_situacao.items():
        chave_sem_acentos = remover_acentos(chave)
        mapeamento_sem_acentos[chave_sem_acentos] = valor
    
    if 'situacao_curso' in df.columns:
        df['situacao_curso'] = df['situacao_curso'].map(mapeamento_sem_acentos).fillna(df['situacao_curso'])
    
    # 8. Salvar arquivo limpo
    nome_saida = caminho_entrada.stem + '_limpo2.csv'
    caminho_saida = pasta / nome_saida
    
    if not df.empty and df.shape[1] > 0:
        # Usar ponto e vírgula como delimitador no arquivo de saída (padrão para PostgreSQL)
        df.to_csv(caminho_saida, index=False, sep=';', encoding='utf-8')
        print(f"\nArquivo limpo salvo como: {caminho_saida}")
        print(f"Dimensões finais: {df.shape[0]} linhas, {df.shape[1]} colunas")
        
        # Gerar relatório final
        print("\n" + "="*60)
        print("RELATÓRIO FINAL DOS DADOS APÓS LIMPEZA")
        print("="*60)
        gerar_relatorio_qualidade(df)
        
        # Análise adicional de valores únicos
        print("\n" + "="*60)
        print("ANÁLISE DE VALORES ÚNICOS EM COLUNAS CATEGÓRICAS")
        print("="*60)
        
        colunas_categoricas = [col for col in df.columns if df[col].dtype == 'object']
        for col in colunas_categoricas[:10]:  # Limitar a 10 colunas para não ficar muito longo
            valores_unicos = df[col].dropna().unique()
            if len(valores_unicos) <= 20:  # Mostrar apenas se tiver até 20 valores únicos
                print(f"\n{col}:")
                print(f"  Total de valores únicos: {len(valores_unicos)}")
                # Mostrar apenas primeiros 10 valores se houver muitos
                if len(valores_unicos) > 10:
                    print(f"  Valores (primeiros 10): {sorted(valores_unicos)[:10]}")
                else:
                    print(f"  Valores: {sorted(valores_unicos)}")
    else:
        print("\nERRO: DataFrame vazio após processamento!")
        caminho_saida = None
    
    return df, caminho_saida

def gerar_relatorio_qualidade(df):
    """Gera um relatório detalhado da qualidade dos dados"""
    
    if df.empty or df.shape[1] == 0:
        print("DataFrame vazio ou sem colunas!")
        return
    
    print(f"Total de linhas: {len(df):,}")
    print(f"Total de colunas: {len(df.columns)}")
    
    # Calcular total de valores nulos
    total_valores = df.size
    if total_valores > 0:
        total_nulos = df.isna().sum().sum()
        percentual_nulos = (total_nulos / total_valores) * 100
        
        print(f"Total de valores no dataset: {total_valores:,}")
        print(f"Valores nulos: {total_nulos:,} ({percentual_nulos:.1f}%)")
    else:
        print("Total de valores no dataset: 0")
        print("Valores nulos: 0")
    
    print("\nDETALHES POR COLUNA:")
    print("-" * 90)
    print(f"{'Coluna':<25} {'Tipo':<15} {'Não-nulos':<10} {'%':<8} {'Exemplo'}")
    print("-" * 90)
    
    for coluna in df.columns:
        tipo = str(df[coluna].dtype)
        nao_nulos = df[coluna].notna().sum()
        percentual = (nao_nulos / len(df)) * 100 if len(df) > 0 else 0
        
        # Pegar exemplo
        exemplos = df[coluna].dropna().head(1)
        exemplo = str(exemplos.iloc[0]) if not exemplos.empty else "N/A"
        if len(exemplo) > 30:
            exemplo = exemplo[:27] + "..."
        
        print(f"{coluna:<25} {tipo:<15} {nao_nulos:<10} {percentual:<8.1f} {exemplo}")
    
    # Resumo das colunas por tipo de dado
    print("\nRESUMO POR TIPO DE DADO:")
    tipos_dados = df.dtypes.value_counts()
    if not tipos_dados.empty:
        for tipo, quantidade in tipos_dados.items():
            print(f"  {tipo}: {quantidade} coluna(s)")

if __name__ == "__main__":
    df, arquivo_saida = limpar_e_preparar_dados()
    
    if df is not None and arquivo_saida is not None and not df.empty:
        print("\n" + "="*60)
        print("PRÓXIMOS PASSOS PARA POSTGRESQL:")
        print("="*60)
        print("1. Arquivo pronto para importação:", arquivo_saida)
        print("2. Use o delimitador: ; (ponto e vírgula)")
        print("3. Encoding: UTF-8")
        
        # Dicas adicionais
        print("\nDICAS PARA IMPORTAÇÃO NO POSTGRESQL:")
        print("1. Use o comando COPY no PostgreSQL:")
        print(f"   COPY nome_da_tabela FROM '{arquivo_saida}' DELIMITER ';' CSV HEADER ENCODING 'UTF-8';")
        print("2. Ou use o pgAdmin para importar via interface gráfica")
        print("3. Verifique os tipos de dados das colunas no PostgreSQL")
        
        # Mostrar primeiras linhas do arquivo salvo
        print("\nPrimeiras linhas do arquivo salvo:")
        try:
            with open(arquivo_saida, 'r', encoding='utf-8') as f:
                for i in range(5):
                    linha = f.readline()
                    if not linha:
                        break
                    if i == 0:
                        print(f"Cabeçalho: {linha[:150]}...")
                    else:
                        print(f"Linha {i}: {linha[:150]}...")
        except Exception as e:
            print(f"Erro ao ler arquivo salvo: {e}")
    else:
        print("\nProcesso interrompido devido a erro ou dados vazios.")