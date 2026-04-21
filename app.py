import streamlit as st
import pandas as pd
import os
import json
from testlist import *

st.set_page_config(page_title="Device Validator", layout="wide")
st.title("🛡️ Device Hardware Validation Station")

test_functions = {
    "SoC Temperature": test_soc_temp,
    "USB Enumeration": test_usb_count,
    "UART Loopback": test_uart_loopback,
    "Flash Drive R/W": test_usb_flash_rw,
    "PWM Loopback (GPIO 13->6)": test_pwm_loopback,
    "Fan Thermal Stress": test_fan_thermal_impact
}

selected_tests = st.sidebar.multiselect("Select Tests", options=list(test_functions.keys()), default=list(test_functions.keys()))
run_button = st.sidebar.button("🚀 Start Validation")

col1, col2 = st.columns([2, 1])
with col1:
    results_container = st.empty()

if run_button:
    if os.path.exists("test_results.json"):
        os.remove("test_results.json")
    
    with open("test_results.json", "w") as f:
        json.dump([], f)
    init_session_log(selected_tests)
    
    for test_name in selected_tests:
        with st.spinner(f"Running {test_name}..."):
            test_functions[test_name]()

        if os.path.exists("test_results.json"):
            with open("test_results.json", "r") as f:
                data = json.load(f)
                df = pd.DataFrame(data)
                def style(v):
                    if v == 'PASS': return 'background-color: #2ecc71; color: white'
                    if v == 'FAIL': return 'background-color: #e74c3c; color: white'
                    return 'background-color: #95a5a6; color: white'
                results_container.table(df.style.map(style, subset=['status']))

    with open("test_results.json", "r") as f:
        final_data = json.load(f)
        passed = sum(1 for r in final_data if r['status'] == 'PASS')
        total = len(selected_tests)

    log_session_summary(passed, total)
    st.success(f"Validation Complete: {passed}/{total} passed.")

with col2:
    st.subheader("📈 System Metrics")
    if os.path.exists("test_results.json"):
        with open("test_results.json", "r") as f:
            try:
                data = json.load(f)
                t = next((i['message'] for i in data if i['test'] == "SoC Temperature"), "N/A")
                st.metric("SoC Temp", t)
            except: pass