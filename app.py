import streamlit as st
import pandas as pd
import re
from decimal import Decimal
from collections import Counter

st.set_page_config(page_title="Сравнение файлов", layout="wide")
st.title("🧮 Сравнение сумм в файлах")
st.write("Загрузите два файла. Программа найдет совпадения и различия, а также покажет сами файлы с подсветкой.")

# Функция извлечения сумм (с фильтром от дат)
def get_sums(text):
    if pd.isna(text): return []
    text = str(text).replace('\xa0', ' ')
    # Удаляем даты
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
        
        # Собираем все суммы
        nums1, nums2 = [], []
        for col in df1.columns:
            for val in df1[col]: nums1.extend(get_sums(val))
        for col in df2.columns:
            for val in df2[col]: nums2.extend(get_sums(val))
            
        c1 = Counter(nums1)
        c2 = Counter(nums2)
        
        # Кнопка сравнения
        if st.button("🔍 Сравнить файлы", type="primary"):
            st.subheader("📊 Сводная таблица (все уникальные суммы)")
            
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
            
            # Красим сводную таблицу
            def highlight_rows(row):
                if row['Статус'] == "✅ Совпадает":
                    return ['background-color: #e6ffed; color: #22863a; font-weight: bold;'] * len(row)
                return ['background-color: #ffeef0; color: #d73a49; font-weight: bold;'] * len(row)
            
            st.dataframe(df_result.style.apply(highlight_rows, axis=1), use_container_width=True)
            
            # Скачивание
            csv = df_result.to_csv(index=False).encode('utf-8-sig')
            st.download_button("💾 Скачать сводку (CSV)", csv, "result.csv", "text/csv")
            
            st.divider()
            st.subheader("📄 Исходные файлы с подсветкой")
            st.write("Зеленым выделены ячейки, где найдены суммы, совпавшие с другим файлом. Красным — суммы, которым не нашлось пары.")
            
            # Функция для покраски ячеек исходных файлов
            def highlight_source(df, other_counter):
                def color_cell(val):
                    sums = get_sums(val)
                    if not sums: return ''
                    # Если хотя бы одна сумма есть в другом файле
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
