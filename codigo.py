import streamlit as st
import pandas as pd
import subprocess
import platform
import re
import time
from datetime import datetime

st.set_page_config(page_title="NetGuard Monitor", page_icon="📡", layout="wide")

# --- Configuração Inicial ---
if 'historico' not in st.session_state:
    st.session_state['historico'] = pd.DataFrame(columns=['Time', 'IP', 'Latency', 'Status'])

# Lista inicial de dispositivos (Podes editar na Sidebar)
if 'targets' not in st.session_state:
    st.session_state['targets'] = [
        {"nome": "Google DNS", "ip": "8.8.8.8"},
        {"nome": "Gateway/Router", "ip": "192.168.1.1"},
        {"nome": "Localhost", "ip": "127.0.0.1"}
    ]

# --- Função de Ping (O Coração do Script) ---
def ping_host(ip):
    """
    Executa um ping ao IP e retorna (Sucesso, Latencia_ms).
    Funciona em Windows e Linux/Mac.
    """
    sistema = platform.system().lower()
    
    # Define os parâmetros baseados no SO
    if sistema == "windows":
        # -n 1: uma tentativa, -w 1000: timeout de 1s
        comando = ["ping", "-n", "1", "-w", "1000", ip]
    else:
        # -c 1: uma tentativa, -W 1: timeout de 1s
        comando = ["ping", "-c", "1", "-W", "1", ip]

    try:
        # Executa o comando no terminal "invisível"
        resultado = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        if resultado.returncode == 0:
            # Se o ping respondeu, vamos tentar extrair o tempo (ms)
            output = resultado.stdout
            
            # Regex para encontrar "tempo=12ms" ou "time=12ms"
            match = re.search(r"(time|tempo)[=<](\d+)", output, re.IGNORECASE)
            latencia = int(match.group(2)) if match else 1
            return True, latencia
        else:
            return False, 0
    except Exception as e:
        return False, 0

# --- Interface Principal ---
st.title("📡 NetGuard: Monitor de Rede")
st.markdown("Painel de controlo em tempo real. **Atualiza a cada 5 segundos.**")

# --- Sidebar: Gestão de Dispositivos ---
with st.sidebar:
    st.header("⚙️ Configuração")
    
    # Editor de Dispositivos
    st.write("Adicionar/Remover IPs:")
    
    # Converter para DF para editar
    df_targets = pd.DataFrame(st.session_state['targets'])
    df_editado = st.data_editor(df_targets, num_rows="dynamic", use_container_width=True)
    
    # Atualizar a lista baseada na edição
    st.session_state['targets'] = df_editado.to_dict('records')
    
    if st.button("Limpar Histórico Gráfico"):
        st.session_state['historico'] = pd.DataFrame(columns=['Time', 'IP', 'Latency', 'Status'])
        st.success("Histórico limpo!")

# --- DASHBOARD AUTOMÁTICO ---
# O 'run_every=5' faz esta parte do código rodar sozinha a cada 5 segundos
@st.fragment(run_every=5)
def dashboard_ativo():
    targets = st.session_state['targets']
    resultados_agora = []
    
    # Criar colunas dinâmicas (3 por linha)
    cols = st.columns(3)
    
    for index, target in enumerate(targets):
        nome = target.get("nome", "Desconhecido")
        ip = target.get("ip", "0.0.0.0")
        
        # Executar o PING
        online, latencia = ping_host(ip)
        
        # Guardar dados para o histórico
        resultados_agora.append({
            'Time': datetime.now(),
            'IP': nome,
            'Latency': latencia if online else 0,
            'Status': 'UP' if online else 'DOWN'
        })
        
        # Visualização no Card
        with cols[index % 3]:
            # Definir cor e ícone
            cor_borda = "green" if online else "red"
            icon = "🟢" if online else "🔴"
            status_text = "ONLINE" if online else "OFFLINE"
            
            # Container com borda visual
            container = st.container(border=True)
            container.markdown(f"### {icon} {nome}")
            container.caption(f"IP: `{ip}`")
            
            if online:
                container.metric("Latência", f"{latencia} ms")
            else:
                container.error("SEM RESPOSTA")

    # --- Atualizar Histórico (Pandas) ---
    novo_df = pd.DataFrame(resultados_agora)
    
    # Adicionar ao histórico global
    if not novo_df.empty:
        st.session_state['historico'] = pd.concat([st.session_state['historico'], novo_df], ignore_index=True)
        
        # Manter apenas os últimos 100 registos para não pesar a memória
        if len(st.session_state['historico']) > 500:
            st.session_state['historico'] = st.session_state['historico'].tail(500)

    # --- Gráfico de Latência ---
    st.divider()
    st.subheader("📉 Histórico de Latência (ms)")
    
    if not st.session_state['historico'].empty:
        # Filtrar apenas quem está UP para o gráfico não ficar cheio de zeros
        df_chart = st.session_state['historico'][st.session_state['historico']['Status'] == 'UP']
        
        st.line_chart(
            df_chart,
            x="Time",
            y="Latency",
            color="IP",
            height=300
        )
    else:
        st.info("A aguardar dados...")

# Chamar a função do dashboard
dashboard_ativo()
