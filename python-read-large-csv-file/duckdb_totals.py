import duckdb

con = duckdb.connect()
con.execute("SET memory_limit = '128MB'")
con.execute("SET threads = 2")
rows = con.sql("""
    SELECT country, count(*) AS orders, round(sum(quantity * unit_price), 2) AS revenue
    FROM read_csv('orders.csv')
    GROUP BY country
    ORDER BY country
""").fetchall()
for country, n, total in rows[:3]:
    print(country, n, total)
