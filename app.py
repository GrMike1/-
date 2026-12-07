import streamlit as st
import pandas as pd
import re
from decimal import Decimal
from collections import Counter

st.set_page_config(page_title="Сравнение сумм", layout="wide")
st.title("🧮 Умное сравнение сумм")
st.write("Программа извлекает только суммы (игнорируя даты) и выравнивает их в одну таблицу.")

# Извлечение чисел (с фильтром от дат)
def get_sums(text):
    if pd.isna(text): return []
    text = str(text).replace('\xa0', ' ')
    # Вырезаем даты
    text = re.sub(r'\d{1,2}[\.\/]\d{1,2}[\.\/]\d{2,4}|\.\d{2,4}|\d{1,2}[\.\/]\d{1,2}', ' ', text)
    # Ищем суммы (с копейками или от 1000)
    pattern = re.compile(r'\b\d+[.,]\d{2}\b|\b\d{4,}\b')
    return [Decimal(m.group(0).replace(',', '.')) for m in pattern.finditer(text)]

files = st.file_uploader("Загрузите 2 файла (Excel или CSV)", accept_multiple_files=True, type=['xlsx', 'csv'])

if files and len(files) >= 2:
    f1, f2 = files[0], files[1]
    
    try:
        # Чтение файлов
        df1 = pd.read_excel(f1, dtype=str) if f1.name.endswith('.xlsx') else pd.read_csv(f1, dtype=str)
        df2 = pd.read_excel(f2, dtype=str) if f2.name.endswith('.xlsx') else pd.read_csv(f2, dtype=str)
        
        if st.button("Сравнить суммы"):
            nums1, nums2 = [], []
            for col in df1.columns:
                for val in df1[col]: nums1.extend(get_sums(val))
            for col in df2.columns:
                for val in df2[col]: nums2.extend(get_sums(val))
                
            c1 = Counter(nums1)
            c2 = Counter(nums2)
            
            # Берем все уникальные числа из обоих файлов и сортируем
            all_nums = sorted(list(set(nums1) | set(nums2)))
            
            table = []
            for num in all_nums:
                cnt1 = c1.get(num, 0)
                cnt2 = c2.get(num, 0)
                
                # Формируем строку для таблицы
                table.append({
                    "Сумма": str(num),
                    "Файл 1": cnt1,
                    "Файл 2": cnt2,
                    "Статус": "✅ Совпадает" if (cnt1 > 0 and cnt2 > 0) else "❌ Различие"
                })
            
            df_result = pd.DataFrame(table)
            
            # Красим строки (зеленый для совпадений, красный для различий)
            def highlight_rows(row):
                if row['Статус'] == "✅ Совпадает":
                    return ['background-color: #e6ffed; color: #22863a; font-weight: bold;'] * len(row)
                return ['background-color: #ffeef0; color: #d73a49; font-weight: bold;'] * len(row)
            
            st.subheader("Результат сравнения")
            st.dataframe(df_result.style.apply(highlight_rows, axis=1), use_container_width=True)
            
            # Кнопка скачивания в Excel
            csv = df_result.to_csv(index=False).encode('utf-8-sig')
            st.download_button("💾 Скачать результат (CSV)", csv, "result.csv", "text/csv")

    except Exception as e:
        st.error(f"Ошибка: {e}")
