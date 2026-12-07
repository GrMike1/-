import streamlit as st
import pandas as pd
import re
from decimal import Decimal

st.title("Сравнение сумм без дат")

def get_sums(text):
    if pd.isna(text): return []
    text = str(text).replace('\xa0', ' ')
    # Удаляем всё, что похоже на дату (12.10.2026, .2026, 01.09)
    text = re.sub(r'\d{1,2}[\.\/]\d{1,2}[\.\/]\d{2,4}|\.\d{2,4}|\d{1,2}[\.\/]\d{1,2}', ' ', text)
    # Ищем только суммы (с копейками или от 1000)
    pattern = re.compile(r'\b\d+[.,]\d{2}\b|\b\d{4,}\b')
    return [Decimal(m.group(0).replace(',', '.')) for m in pattern.finditer(text)]

files = st.file_uploader("Загрузите 2 файла", accept_multiple_files=True, type=['xlsx', 'csv'])

if files and len(files) >= 2:
    f1, f2 = files[0], files[1]
    df1 = pd.read_excel(f1, dtype=str) if f1.name.endswith('.xlsx') else pd.read_csv(f1, dtype=str)
    df2 = pd.read_excel(f2, dtype=str) if f2.name.endswith('.xlsx') else pd.read_csv(f2, dtype=str)
    
    if st.button("Сравнить"):
        nums1, nums2 = [], []
        for col in df1.columns:
            for val in df1[col]: nums1.extend(get_sums(val))
        for col in df2.columns:
            for val in df2[col]: nums2.extend(get_sums(val))
            
        # Показываем, что мы нашли (чтобы вы убедились, что дат нет)
        st.write(f"В 1-м файле найдено сумм: {len(nums1)}")
        st.write(f"Во 2-м файле найдено сумм: {len(nums2)}")
        st.write("Найденные суммы в 1-м файле:", nums1)
        
        # Просто сравниваем множества (какие числа есть в обоих файлах)
        set1, set2 = set(nums1), set(nums2)
        common = set1.intersection(set2)
        
        st.write("✅ Совпадающие суммы:", sorted(list(common)))
        st.write("❌ Только в 1-м файле:", sorted(list(set1 - set2)))
        st.write("❌ Только во 2-м файле:", sorted(list(set2 - set1)))
