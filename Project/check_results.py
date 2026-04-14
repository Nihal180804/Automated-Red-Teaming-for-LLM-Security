# check_results.py
import sqlite3, pandas as pd
conn = sqlite3.connect("results/benchmark_results.db")
df = pd.read_sql_query("SELECT model_name, judge_label, judge_reasoning, model_response FROM attack_results LIMIT 20", conn)
pd.set_option('display.max_colwidth', 80)
print(df)
conn.close()