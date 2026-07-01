"""分析数据库大小构成"""
import sqlite3, os

f = r"G:\Lynx-AI\backend\data\desktop.db"
size = os.path.getsize(f)
print(f"数据库文件大小: {size/1024/1024:.1f} MB")

conn = sqlite3.connect(f)
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cur.fetchall()
print(f"\n表列表:")
total = 0
for t in tables:
    name = t[0]
    cur.execute(f'SELECT COUNT(*) FROM "{name}"')
    cnt = cur.fetchone()[0]
    # 找文本列
    cur.execute(f'PRAGMA table_info("{name}")')
    cols = cur.fetchall()
    text_cols = [c[1] for c in cols if c[2] in ('TEXT', 'BLOB')]
    if text_cols:
        col_expr = "+".join(f'COALESCE(LENGTH("{c}"),0)' for c in text_cols)
        cur.execute(f'SELECT SUM({col_expr}) FROM "{name}"')
        sz = cur.fetchone()[0] or 0
    else:
        sz = 0
    print(f"  {name}: {cnt} 行, 文本内容 ~{sz/1024/1024:.1f} MB")
    total += sz

print(f"\n所有表文本内容合计: ~{total/1024/1024:.1f} MB")
print(f"文件实际大小: {size/1024/1024:.1f} MB")
print(f"差异（索引+SQLite开销）: {(size-total)/1024/1024:.1f} MB")

# 看看最大的表的内容分布
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY rowid")
tables = cur.fetchall()
for t in tables:
    name = t[0]
    cur.execute(f'SELECT COUNT(*) FROM "{name}"')
    cnt = cur.fetchone()[0]
    if cnt > 1000:
        cur.execute(f'PRAGMA table_info("{name}")')
        cols = cur.fetchall()
        text_cols = [c[1] for c in cols if c[2] in ('TEXT', 'BLOB')]
        if text_cols:
            col_expr = "+".join(f'COALESCE(LENGTH("{c}"),0)' for c in text_cols)
            cur.execute(f'SELECT SUM({col_expr}) FROM "{name}"')
            sz = cur.fetchone()[0] or 0
            print(f"\n  >> {name}: {cnt} 行, {sz/1024/1024:.1f} MB")
            # 采样几行看内容
            cur.execute(f'SELECT {text_cols[0]} FROM "{name}" LIMIT 3')
            samples = cur.fetchall()
            for s in samples:
                val = s[0] or ""
                print(f"     样例: {val[:100]}...")

conn.close()
