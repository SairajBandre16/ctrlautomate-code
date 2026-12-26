import sqlite3

con = sqlite3.connect("exp.db")
for _ in range(200):
    v = con.execute("SELECT v FROM c WHERE k = 'n'").fetchone()[0]
    con.execute("UPDATE c SET v = ? WHERE k = 'n'", (v + 1,))
    con.commit()
con.close()
