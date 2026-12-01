import streamlit as st
from google import genai
import pandas as pd
import os
from datetime import datetime

st.set_page_config(page_title="ALGOVISION AI Receptionist", page_icon="🤖", layout="centered")

# बैकएंड से सुरक्षित API Key और पासवर्ड लें
API_KEY = st.secrets.get("GEMINI_API_KEY", "")
OWNER_PASSWORD = st.secrets.get("OWNER_PASSWORD", "algovision123")

# क्लाइंट की जानकारी (इसे हर क्लाइंट के लिए बदल सकते हैं)
BUSINESS_NAME = st.secrets.get("BUSINESS_NAME", "Apex Coaching Institute, Neemrana")
BUSINESS_DETAILS = st.secrets.get("BUSINESS_DETAILS", """
- कोर्स: IIT-JEE, NEET, Class 9-12 Foundation
- फीस: Class 9-10 (₹25,000/वर्ष), Class 11-12 JEE/NEET (₹65,000/वर्ष)
- समय: सुबह 8:00 बजे से शाम 6:00 बजे तक
- पता: मेन मार्केट, नीमराना, राजस्थान
- ऑफर: पहले 3 दिन की फ्री डेमो क्लास उपलब्ध है।
""")

st.title(f"🤖 {BUSINESS_NAME}")
st.caption("24x7 Smart AI Assistant | Powered by ALGOVISION AI SOLUTIONS")

LEAD_FILE = "client_leads.csv"

def save_lead(name, phone, query):
    # मोबाइल नंबर के आगे '+' लगाने से Excel में E+09 नहीं दिखेगा
    clean_phone = f"+91-{phone}" if phone and not phone.startswith("+") else phone
    new_data = pd.DataFrame([{
        "Date_Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Customer_Name": name,
        "Phone_Number": clean_phone,
        "Customer_Query": query
    }])
    if os.path.exists(LEAD_FILE):
        new_data.to_csv(LEAD_FILE, mode="a", header=False, index=False)
    else:
        new_data.to_csv(LEAD_FILE, index=False)

tab1, tab2 = st.tabs(["💬 ग्राहक सहायता (Ask Anything)", "🔒 मालिक लॉगिन (Owner Excel)"])

with tab1:
    with st.expander("📋 फ्री डेमो / कॉल बैक के लिए अपना नाम और नंबर दें", expanded=True):
        col1, col2 = st.columns(2)
        cust_name = col1.text_input("आपका नाम", placeholder="जैसे: राहुल शर्मा")
        cust_phone = col2.text_input("मोबाइल नंबर", placeholder="जैसे: 9876543210")

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": f"नमस्ते! {BUSINESS_NAME} में आपका स्वागत है। आप फीस, समय या कोर्सेज के बारे में क्या जानना चाहते हैं?"}
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if user_prompt := st.chat_input("यहाँ अपना सवाल लिखें (जैसे: फीस कितनी है?)..."):
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        active_key = API_KEY if API_KEY else st.sidebar.text_input("Local Test API Key:", type="password")
        if not active_key:
            st.error("⚠️ सिस्टम कॉन्फ़िगरेशन बाकी है (API Key सेट करें)।")
        else:
            try:
                client = genai.Client(api_key=active_key)
                system_instruction = f"""
                आप '{BUSINESS_NAME}' के विनम्र और स्मार्ट AI रिसेप्शनिस्ट हैं।
                बिज़नेस की जानकारी:
                {BUSINESS_DETAILS}
                
                नियम:
                1. ग्राहक जिस भाषा (हिंदी, Hinglish, या English) में पूछे, उसी में 3-4 लाइन का सटीक और विनम्र जवाब दें।
                2. केवल दी गई जानकारी के आधार पर उत्तर दें; गलत वादा न करें।
                3. अंत में विज़िट या फ्री डेमो के लिए प्रोत्साहित करें।
                """
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=f"{system_instruction}\n\nग्राहक का सवाल: {user_prompt}"
                )
                bot_reply = response.text

                st.session_state.messages.append({"role": "assistant", "content": bot_reply})
                with st.chat_message("assistant"):
                    st.markdown(bot_reply)

                save_lead(cust_name if cust_name else "Visitor", cust_phone if cust_phone else "Not Provided", user_prompt)

            except Exception as e:
                st.error(f"त्रुटि: {e}")

with tab2:
    st.subheader("🔐 केवल दुकान/संस्थान के मालिक के लिए")
    pwd = st.text_input("मालिक का पासवर्ड डालें:", type="password")
    if pwd == OWNER_PASSWORD:
        st.success("✅ लॉगिन सफल!")
        if os.path.exists(LEAD_FILE):
            df = pd.read_csv(LEAD_FILE)
            st.metric("कुल पूछताछ (Total Leads)", len(df))
            st.dataframe(df, use_container_width=True)
            
            csv_data = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 पूरी लिस्ट Excel (CSV) में डाउनलोड करें",
                data=csv_data,
                file_name="Customer_Leads_Report.csv",
                mime="text/csv"
            )
        else:
            st.info("अभी तक कोई ग्राहक डेटा नहीं आया है।")
    elif pwd:
        st.error("❌ गलत पासवर्ड!")