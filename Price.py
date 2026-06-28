import streamlit as st
import pandas as pd
from datetime import datetime
import io

# إعدادات الصفحة
st.set_page_config(page_title="Price Report Generator", layout="wide")

# --- تنسيق CSS: محاذاة لليسار، خط عريض جداً، وعرض محدد ---
st.markdown("""
<style>
    .report-table-container {
        display: block;
        margin: 10px 0 30px 0;
    }
    .report-table {
        width: 100%;
        max-width: 420px;
        border-collapse: collapse;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        border-radius: 5px;
        overflow: hidden;
    }
    .report-table th {
        background-color: #4b5e97 !important;
        color: white !important;
        padding: 10px;
        text-align: center;
        border: 1px solid #ddd;
        font-weight: 900 !important;
        font-size: 1.1rem;
    }
    .report-table td {
        padding: 8px;
        text-align: center;
        border: 1px solid #ddd;
        font-weight: 800 !important;
        color: #1e293b;
        font-size: 1rem;
    }
    .total-row {
        background-color: #d1e7dd !important;
    }
    .total-row td {
        color: #0f5132 !important;
        font-weight: 900 !important;
    }
    .stSubheader {
        text-align: left !important;
        margin-bottom: 5px !important;
    }
</style>
""", unsafe_allow_html=True)

# --- واجهة التحكم الجانبية (Sidebar) ---
st.sidebar.header("⚙️ إعدادات الأسعار المتغيرة")

# دالة مساعدة لإنشاء خانات الأسعار في القائمة الجانبية
def price_input_group(label_prefix, default_old_val, default_new_val, default_old_name, default_new_name):
    col1, col2 = st.sidebar.columns(2)
    val_old = col1.number_input(f"سعر {label_prefix} (قديم)", value=default_old_val)
    val_new = col2.number_input(f"سعر {label_prefix} (جديد)", value=default_new_val)

    name_old = st.sidebar.text_input(f"مسمى {label_prefix} القديم", default_old_name)
    name_new = st.sidebar.text_input(f"مسمى {label_prefix} الجديد", default_new_name)
    return {val_old: name_old, val_new: name_new}

# تعريف كافة الفئات السعرية (قديم وجديد لكل فئة)
all_prices_map = {}

# تحديث فئة Sec بالسعر الجديد 545
with st.sidebar.expander("فئة 500 / 545", expanded=False):
    all_prices_map.update(price_input_group("500", 520, 545, "Sec 520 (Old)", "Sec 545 (New)"))

# تحديث فئة Basic بالسعر الجديد 695
with st.sidebar.expander("فئة 620 / 695", expanded=False):
    all_prices_map.update(price_input_group("620", 650, 695, "Basic 650 (Old)", "Basic 695 (New)"))

# فئة السنتين بسعر 1100
with st.sidebar.expander("فئة السنتين (1000 / 1100)", expanded=True):
    all_prices_map.update(price_input_group("سنتين", 1000, 1100, "2 Years 1000", "2 Years 1100 (New)"))

# تحديث فئة 3 سنوات بالسعر الجديد 1400
with st.sidebar.expander("فئة 3 سنوات (1350 / 1400)", expanded=True):
    all_prices_map.update(price_input_group("3 سنوات", 1350, 1400, "3 Years 1350", "3 Years 1400 (New)"))

st.sidebar.subheader("📅 التواريخ")
default_date = datetime.now().date()
start_date = st.sidebar.date_input("Start Date", default_date)
end_date = st.sidebar.date_input("End Date", default_date)
daily_date = st.sidebar.date_input("Daily Date", default_date)

# --- الواجهة الرئيسية ---
st.title("📊 Price Report Generator")
uploaded_file = st.file_uploader("رفع ملف الإكسيل", type=["xlsx", "xls"])

if uploaded_file:
    try:
        df = pd.read_excel(uploaded_file)
        df['Product Date'] = pd.to_datetime(df['Product Date'], dayfirst=True, errors='coerce')
        df = df.dropna(subset=['Product Date'])

        # الفلاتر (الحالات، الفرق، Agent Code)
        excluded_status = ['Deleted', 'Destroyed', 'Pending Destroyed']
        df = df[~df['Product Status'].isin(excluded_status)]
        df = df[~df['Team Name'].str.contains('NCC|OLM', na=False)]

        if 'Agent Code' in df.columns:
            df['Agent Code'] = df['Agent Code'].astype(str)
            df = df[df['Agent Code'] != '201101']

        # تصفية البيانات بناءً على قائمة الأسعار المعرفة (القديمة والجديدة)
        valid_prices = list(all_prices_map.keys())
        df = df[df['Price'].isin(valid_prices)]

        mask = (df['Product Date'].dt.date >= start_date) & (df['Product Date'].dt.date <= end_date)
        filtered_df = df.loc[mask]

        def display_custom_table(title, data, is_daily=False):
            st.subheader(title)
            work_df = data[data['Product Date'].dt.date == daily_date] if is_daily else data

            if not work_df.empty:
                # تجميع حسب السعر الفعلي الموجود في الملف
                summary = work_df.groupby('Price')['Price'].count().rename('Count').reset_index()
                summary['Category'] = summary['Price'].map(all_prices_map)
                summary = summary.sort_values('Price')
                total = summary['Count'].sum()

                html = f"""
                <div class="report-table-container">
                    <table class="report-table">
                        <thead>
                            <tr><th>Price Category</th><th>Total Count</th></tr>
                        </thead>
                        <tbody>
                """
                for _, row in summary.iterrows():
                    html += f"<tr><td>{row['Category']}</td><td>{row['Count']}</td></tr>"

                html += f"""
                            <tr class="total-row"><td>Total Units</td><td>{total}</td></tr>
                        </tbody>
                    </table>
                </div>
                """
                st.markdown(html, unsafe_allow_html=True)
            else:
                st.warning(f"لا توجد بيانات لـ: {title}")

        # تقسيم البيانات لـ MMC وغير MMC
        non_mmc = filtered_df[~filtered_df['Product Name'].str.contains('MMC', na=False)]
        mmc = filtered_df[filtered_df['Product Name'].str.contains('MMC', na=False)]

        tab1, tab2 = st.tabs(["📌 Standard Reports", "💎 MMC Reports"])

        s_str, e_str, d_str = start_date.strftime('%d/%m/%Y'), end_date.strftime('%d/%m/%Y'), daily_date.strftime('%d/%m/%Y')

        with tab1:
            display_custom_table(f"Overall: {s_str} to {e_str}", non_mmc)
            display_custom_table(f"Daily: {d_str}", non_mmc, is_daily=True)

        with tab2:
            display_custom_table(f"Overall MMC Report", mmc)
            display_custom_table(f"Daily MMC: {d_str}", mmc, is_daily=True)

    except Exception as e:
        st.error(f"Error: {e}")
else:
    st.info("الرجاء رفع الملف للبدء...")
