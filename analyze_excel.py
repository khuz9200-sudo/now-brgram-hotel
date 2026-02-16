import pandas as pd
import os

file_path = r"c:\Users\HP\Desktop\hotel last 1-12-2024.xlsx"

print(f"Reading file: {file_path}")

try:
    # Read the excel file - try to read all sheets to see what's inside
    xl = pd.ExcelFile(file_path)
    print(f"Sheets found: {xl.sheet_names}")
    
    for sheet in xl.sheet_names:
        print(f"\n{'='*50}")
        print(f"Analyzing Sheet: {sheet}")
        print(f"{'='*50}")
        
        df = pd.read_excel(file_path, sheet_name=sheet)
        print(f"Columns: {list(df.columns)}")
        print(f"Total Rows: {len(df)}")
        print("\nFirst 3 rows:")
        print(df.head(3))
        print("\nNull values per column:")
        print(df.isnull().sum())

except Exception as e:
    print(f"Error reading file: {e}")
