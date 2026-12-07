import streamlit as st
import pandas as pd
import re
from decimal import Decimal
from collections import Counter

st.set_page_config(page_title="Сравнение файлов", layout="wide")
st.title("🧮 Сравнение сумм в файлах")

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
            
            # --- 1. СТАТИСТИКА ---
            common_nums = set(nums1) & set(nums2)
            diff_1 = set(nums1) - set(nums2)
            diff_2 = set(nums2) - set(nums1)
            
            st.subheader("📈 Статистика")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Всего в 1-м файле", len(nums1), f"Уникальных: {len(set(nums1))}")
            col2.metric("Всего во 2-м файле", len(nums2), f"Уникальных: {len(set(nums2))}")
            col3.metric("✅ Совпало (уникальных)", len(common_nums), delta_color="normal")
            col4.metric("❌ Не совпало (уникальных)", len(diff_1) + len(diff_2), delta_color="inverse")
            
            st.divider()

            # --- 2. ПОСТРОЧНЫЙ ВЫВОД (Друг напротив друга) ---
            st.subheader("📊 Сопоставление чисел")
            st.write("Слева числа из первого файла, справа — из второго. Зеленые строки — совпадения, красные — различия.")
            
            # Готовим списки для вывода (выравниваем)
            list1, list2, statuses = [], [], []
            
            # Сначала те, что совпали
            for num in sorted(common_nums):
                # Повторяем столько раз, сколько максимум из двух (чтобы не терять дубликаты)
                count = max(c1[num], c2[num])
                for _ in range(count):
                    list1.append(str(num))
                    list2.append(str(num))
                    statuses.append("✅ Совпадает")
                    
            # Теперь те, что только в 1-м
            for num in sorted(diff_1):
                for _ in range(c1[num]):
                    list1.append(str(num))
                    list2.append("—")
                    statuses.append("❌ Только в 1-м")
                    
            # Теперь те, что только во 2-м
            for num in sorted(diff_2):
                for _ in range(c2[num]):
                    list1.append("—")
                    list2.append(str(num))
                    statuses.append("❌ Только во 2-м")
            
            df_match = pd.DataFrame({
                "Файл 1": list1,
                "Файл 2": list2,
                "Статус": statuses
            })
            
            # Покраска для сводной таблицы
            def highlight_matches(row):
                if row['Статус'].startswith("✅"):
                    return ['background-color: #e6ffed; color: #22863a; font-weight: bold;'] * 3
                return ['background-color: #ffeef0; color: #d73a49; font-weight: bold;'] * 3
                
            st.dataframe(df_match.style.apply(highlight_matches, axis=1), use_container_width=True, height=400)
            
            csv = df_match.to_csv(index=False).encode('utf-8-sig')
            st.download_button("💾 Скачать результат (CSV)", csv, "result.csv", "text/csv")
            
            st.divider()

            # --- 3. ИСХОДНЫЕ ФАЙЛЫ С ПОДСВЕТКОЙ ---
            st.subheader("📄 Исходные файлы")
            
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
