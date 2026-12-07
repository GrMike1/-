import streamlit as st
import pandas as pd
import re
from decimal import Decimal
from collections import Counter

st.set_page_config(page_title="Сравнение файлов", layout="wide")
st.title("🧮 Сравнение сумм в файлах")
st.write("Программа находит совпадения и различия, а также показывает статистику и сами файлы с подсветкой.")

def get_sums(text):
    if pd.isna(text): return []
    text = str(text).replace('\xa0', ' ')
    text = re.sub(r'\d{1,2}[\.\/]\d{1,2}[\.\/]\d{2,4}|\.\d{2,4}|\d{1,2}[\.\/]\d{1,2}', ' ', text)
    pattern = re.compile(r'\b\d+[.,]\d{2}\b|\b\d{4,}\b')
    return [Decimal(m.group(0).replace(',', '.')) for m in pattern.finditer(text)]

files = st.file_uploader("Загрузите 2 файла (Excel или CSV)", accept_multiple_files=True, type=['xlsx', 'csv'])

if files and len(files) >= 2:
    f1, f2 = files[0], files[1]
    
    try:
        df1 = pd.read_excel(f1, dtype=str) if f1.name.endswith('.xlsx') else pd.read_csv(f1, dtype=str)
        df2 = pd.read_excel(f2, dtype=str) if f2.name.endswith('.xlsx') else pd.read_csv(f2, dtype=str)
        
        nums1, nums2 = [], []
        for col in df1.columns:
            for val in df1[col]: nums1.extend(get_sums(val))
        for col in df2.columns:
            for val in df2[col]: nums2.extend(get_sums(val))
            
        c1 = Counter(nums1)
        c2 = Counter(nums2)
        
        if st.button("🔍 Сравнить файлы", type="primary"):
            
            # --- СТАТИСТИКА ---
            # Вычисляем метрики
            total_unique_1 = len(set(nums1))
            total_unique_2 = len(set(nums2))
            
            # Пересечение (совпадающие уникальные числа)
            common_nums = set(nums1) & set(nums2)
            matched_count = len(common_nums)
            
            # Различия (только в 1 или только во 2)
            diff_count_1 = len(set(nums1) - set(nums2))
            diff_count_2 = len(set(nums2) - set(nums1))
            total_diff = diff_count_1 + diff_count_2
            
            st.subheader("📈 Статистика по числам")
            col1, col2, col3, col4 = st.columns(4)
            
            col1.metric("Всего сумм в 1-м файле", len(nums1), f"Уникальных: {total_unique_1}")
            col2.metric("Всего сумм во 2-м файле", len(nums2), f"Уникальных: {total_unique_2}")
            col3.metric("✅ Совпало (уникальных)", matched_count, delta_color="normal")
            col4.metric("❌ Не совпало (уникальных)", total_diff, delta_color="inverse")
            
            st.divider()

            # --- СВОДНАЯ ТАБЛИЦА ---
            st.subheader("📊 Сводная таблица")
            all_nums = sorted(list(set(nums1) | set(nums2)))
            table = []
            for num in all_nums:
                cnt1 = c1.get(num, 0)
                cnt2 = c2.get(num, 0)
                table.append({
                    "Сумма": str(num),
                    "Файл 1 (шт.)": cnt1,
                    "Файл 2 (шт.)": cnt2,
                    "Статус": "✅ Совпадает" if (cnt1 > 0 and cnt2 > 0) else "❌ Различие"
                })
            
            df_result = pd.DataFrame(table)
            
            def highlight_rows(row):
                if row['Статус'] == "✅ Совпадает":
                    return ['background-color: #e6ffed; color: #22863a; font-weight: bold;'] * len(row)
                return ['background-color: #ffeef0; color: #d73a49; font-weight: bold;'] * len(row)
            
            st.dataframe(df_result.style.apply(highlight_rows, axis=1), use_container_width=True)
            
            csv = df_result.to_csv(index=False).encode('utf-8-sig')
            st.download_button("💾 Скачать сводку (CSV)", csv, "result.csv", "text/csv")
            
            st.divider()

            # --- ИСХОДНЫЕ ФАЙЛЫ ---
            st.subheader("📄 Исходные файлы с подсветкой")
            st.write("Зеленым выделены ячейки с совпавшими суммами. Красным — суммы, которым не нашлось пары.")
            
            def highlight_source(df, other_counter):
                def color_cell(val):
                    sums = get_sums(val)
                    if not sums: return ''
                    if any(other_counter[s] > 0 for s in sums):
                        return 'background-color: #e6ffed; color: #22863a'
                    return 'background-color: #ffeef0; color: #d73a49'
                return df.style.map(color_cell)
            
            col_left, col_right = st.columns(2)
            with col_left:
                st.markdown(f"**{f1.name}**")
                st.dataframe(highlight_source(df1, c2), use_container_width=True)
            with col_right:
                st.markdown(f"**{f2.name}**")
                st.dataframe(highlight_source(df2, c1), use_container_width=True)

    except Exception as e:
        st.error(f"Ошибка чтения файлов: {e}")
