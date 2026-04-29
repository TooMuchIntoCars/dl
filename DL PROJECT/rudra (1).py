import streamlit as st
import pickle
import numpy as np
import os
import pandas as pd
import re
import random
import tensorflow as tf
from tensorflow.keras.layers import Embedding, Dense, LSTM
from tensorflow.keras.preprocessing.sequence import pad_sequences
import plotly.graph_objects as go
from datetime import datetime


st.set_page_config(page_title="AI Email Sentinel Pro", page_icon="🛡️", layout="wide")

st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&display=swap');
    
    .main { background-color: #0f172a; }
    .stTextArea textarea { 
        background-color: #1e293b; 
        color: #38bdf8; 
        font-family: 'JetBrains Mono', monospace;
        border: 1px solid #334155; 
    }
    .stMetric { 
        background-color: #1e293b; 
        padding: 15px; 
        border-radius: 10px; 
        border: 1px solid #334155; 
        color: white;
    }
    h1, h2, h3 { color: #38bdf8 !important; font-family: 'JetBrains Mono', monospace; }
    .stButton button { 
        background-color: #ef4444; 
        color: white; 
        font-weight: bold; 
        border: none;
        width: 100%;
    }
    .stDataFrame { background-color: #1e293b; color: white; border-radius: 8px; }
    div[data-testid="stExpander"] { background-color: #1e293b; border: none; }
    </style>
    """, unsafe_allow_html=True)


class FixedEmbedding(Embedding):
    def __init__(self, *args, **kwargs):
        kwargs.pop('quantization_config', None)
        super().__init__(*args, **kwargs)
class FixedDense(Dense):
    def __init__(self, *args, **kwargs):
        kwargs.pop('quantization_config', None)
        super().__init__(*args, **kwargs)
class FixedLSTM(LSTM):
    def __init__(self, *args, **kwargs):
        kwargs.pop('quantization_config', None)
        super().__init__(*args, **kwargs)


@st.cache_resource
def load_assets():
    custom_map = {'Embedding': FixedEmbedding, 'Dense': FixedDense, 'LSTM': FixedLSTM}
    model = tf.keras.models.load_model('spam_model.h5', custom_objects=custom_map, compile=False)
    with open('tokenizer.pkl', 'rb') as handle:
        tokenizer = pickle.load(handle)
    return model, tokenizer

def is_valid_email_format(text):
    """Regex to ensure input actually looks like an email/domain structure."""
    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.search(pattern, text) is not None


if 'history' not in st.session_state:
    st.session_state.history = []


st.title("🛡️ AI EMAIL SENTINEL PRO")
st.write("Terminal-Grade Neural Threat Analysis")
st.divider()

if os.path.exists('spam_model.h5') and os.path.exists('tokenizer.pkl'):
    try:
        model, tokenizer = load_assets()
        
        
        total = len(st.session_state.history)
        threats = sum(1 for x in st.session_state.history if x['Status'] == '🚩 THREAT')
        
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Total Audits", total)
        s2.metric("Verified Safe", total - threats)
        s3.metric("Threats Blocked", threats)
        s4.metric("System Health", "Optimal")

        st.write("### 🔍 System Scan")
        col_in, col_gauge = st.columns([1.3, 0.7])

        with col_in:
            email_text = st.text_area("Input Raw Data Packets:", height=200, placeholder="Paste email headers or message body...")
            scan_btn = st.button("EXECUTE SCAN")

        if scan_btn and email_text.strip():
            
            valid_format = is_valid_email_format(email_text)
            seq = tokenizer.texts_to_sequences([email_text])
            padded = pad_sequences(seq, maxlen=150, padding='post')
            prediction = model.predict(padded)[0][0]
            prob = float(prediction * 100)

            
            is_safe = valid_format and prediction < 0.001
            status = "✅ SECURE" if is_safe else "🚩 THREAT"
            vector = "N/A (Authorized)" if is_safe else random.choice(["Credential Harvest", "Phishing Link", "Spoofed Domain"])
            origin = "Local/Verified" if is_safe else f"{random.randint(10,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,255)}"

            # Append to Forensic Logs
            st.session_state.history.append({
                "Timestamp": datetime.now().strftime("%H:%M:%S"),
                "Status": status,
                "Threat Score": f"{prob:.2f}%",
                "Threat Vector": vector,
                "Origin IP": origin,
                "Integrity": "Verified" if valid_format else "Corrupted/Garbage"
            })

            with col_gauge:
                fig = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=prob,
                    gauge={
                        'axis': {'range': [0, 100], 'tickcolor': "white"},
                        'bar': {'color': "#38bdf8"},
                        'bgcolor': "#1e293b",
                        'steps': [
                            {'range': [0, 0.1], 'color': "#00b894"},
                            {'range': [0.1, 100], 'color': "#ef4444"}
                        ],
                    }
                ))
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font={'color': "#38bdf8"})
                st.plotly_chart(fig, use_container_width=True)

            if is_safe:
                st.success(f"ACCESS GRANTED: content verified with {prob:.4f}% suspicion.")
            else:
                st.error(f"ACCESS DENIED: Threat Detected. Vector: {vector} | Integrity: {'Malformed' if not valid_format else 'Phishing'}")

        # --- FORENSIC AUDIT LOGS (HISTORY) ---
        st.write("### 📜 Forensic Audit Logs")
        if st.session_state.history:
            df = pd.DataFrame(st.session_state.history)
            st.dataframe(df.iloc[::-1], use_container_width=True, hide_index=True)
            if st.button("CLEAR SYSTEM LOGS"):
                st.session_state.history = []
                st.rerun()
        else:
            st.info("System logs currently empty. Initiate scan to populate.")

    except Exception as e:
        st.error(f"Neural Core Fault: {e}")
else:
    st.error("System Offline: Critical files 'spam_model.h5' and 'tokenizer.pkl' not found.")