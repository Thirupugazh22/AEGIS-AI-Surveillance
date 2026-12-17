import sqlite3

conn = sqlite3.connect('surveillance.db')
cur = conn.cursor()

# Get column names first
cur.execute("PRAGMA table_info(analysis_sessions)")
cols = cur.fetchall()
print("Columns in analysis_sessions:")
for c in cols:
    print(" ", c)

print()

# Get latest sessions
cur.execute("SELECT * FROM analysis_sessions ORDER BY created_at DESC LIMIT 5")
rows = cur.fetchall()
print("=== Latest 5 Sessions ===")
for r in rows:
    print(r)

conn.close()
