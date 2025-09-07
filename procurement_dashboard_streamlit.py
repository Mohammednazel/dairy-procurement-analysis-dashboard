import pandas as pd
import os
import streamlit as st
import plotly.express as px
import requests

# Set wide layout
st.set_page_config(page_title="Dairy Procurement Dashboard", layout="wide")

# -------------------- LOAD DATA -------------------- #
def load_api_data(api_url, file_name):
    try:
        df = pd.DataFrame(requests.get(api_url).json())
        return df
    except Exception as e:
        if os.path.exists(file_name):
            return pd.read_csv(file_name)
        else:
            st.error(f"Data not available: {file_name}")
            st.stop()

procurement_url = "https://c9fc81591200.ngrok-free.app/api/procurement"
sku_url = "https://c9fc81591200.ngrok-free.app/api/sku-recommendations"

df1 = load_api_data(procurement_url, "procurement.csv")
df2 = load_api_data(sku_url, "sku_recommendations.csv")

# Merge datasets on Normalized_SKU
if 'Normalized_SKU' in df1.columns and 'Normalized_SKU' in df2.columns:
    df = pd.merge(df1, df2, on='Normalized_SKU', how="left")
else:
    df = df1.copy()

# Convert Purchase_Date to Month
if 'Purchase_Date' in df:
    df['Purchase_Date'] = pd.to_datetime(df['Purchase_Date'])
    df['Month'] = df['Purchase_Date'].dt.strftime('%B')

# -------------------- SIDEBAR FILTERS -------------------- #
st.sidebar.header("Filters")
for col in ['SKU_ID','SKU_Description','Department','Supplier','Contract_Status','Normalized_SKU','Recommended_Supplier']:
    if col in df.columns:
        selected_vals = st.sidebar.multiselect(f"Filter by {col}", df[col].unique())
        if selected_vals:
            df = df[df[col].isin(selected_vals)]

# -------------------- KPI METRICS -------------------- #
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total Spend", f"₹{df['Total_Cost'].sum():,.2f}" if 'Total_Cost' in df else "N/A")
with col2:
    st.metric("Total Quantity", f"{df['Quantity'].sum():,.0f}" if 'Quantity' in df else "N/A")
with col3:
    st.metric("Avg Unit Price", f"₹{df['Unit_Price'].mean():,.2f}" if 'Unit_Price' in df else "N/A")

# -------------------- CHARTS -------------------- #
if 'Month' in df and 'Total_Cost' in df:
    monthly = df.groupby('Month')['Total_Cost'].sum().reset_index()
    month_order = ['January','February','March','April','May','June','July','August','September','October','November','December']
    monthly['Month'] = pd.Categorical(monthly['Month'], categories=month_order, ordered=True)
    monthly = monthly.sort_values('Month')

    fig_trend = px.line(monthly, x='Month', y='Total_Cost', markers=True,
                        title="Spend Trend (by Month)",
                        text=monthly['Total_Cost'].apply(lambda x: f"{round(x/1e6,1)}M"))
    fig_trend.update_traces(textposition="top center", line=dict(color="#00C897", width=3))
    st.plotly_chart(fig_trend, use_container_width=True)

col4, col5 = st.columns(2)
with col4:
    if 'Department' in df and 'Total_Cost' in df:
        dept_spend = df.groupby('Department')['Total_Cost'].sum().reset_index()
        fig_pie = px.pie(dept_spend, values='Total_Cost', names='Department',
                         title="Spend by Department", hole=0.5,
                         color_discrete_sequence=px.colors.qualitative.Set2)
        fig_pie.update_traces(textinfo='label+percent', textfont_size=14)
        st.plotly_chart(fig_pie, use_container_width=True)

with col5:
    if 'SKU_Description' in df and 'Total_Cost' in df:
        item_spend = df.groupby('SKU_Description')['Total_Cost'].sum().reset_index().sort_values(by='Total_Cost', ascending=False).head(10)
        fig_bar = px.bar(item_spend, x='SKU_Description', y='Total_Cost',
                         text=item_spend['Total_Cost'].apply(lambda x: f"{round(x/1e6,1)}M"),
                         title="Top 10 Items by Spend", color_discrete_sequence=["#FF6B6B"])
        fig_bar.update_traces(textposition="outside")
        st.plotly_chart(fig_bar, use_container_width=True)

# -------------------- DETAILED TABLE -------------------- #
if {'Department','SKU_Description','Supplier','Quantity','Unit_Price','Total_Cost'}.issubset(df.columns):
    st.dataframe(df[['Department','SKU_Description','Supplier','Quantity','Unit_Price','Total_Cost']])

# -------------------- SUPPLIER PRICE -------------------- #
if 'Supplier' in df and 'Unit_Price' in df:
    supplier_price = df.groupby('Supplier')['Unit_Price'].mean().reset_index()
    fig_sup = px.bar(supplier_price.sort_values(by='Unit_Price'),
                     x='Supplier', y='Unit_Price',
                     text=supplier_price['Unit_Price'].round(1),
                     title="Supplier Price",
                     color='Unit_Price', color_continuous_scale="RdYlGn")
    fig_sup.update_traces(textposition="outside")
    st.plotly_chart(fig_sup, use_container_width=True)
