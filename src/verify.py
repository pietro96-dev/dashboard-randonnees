import duckdb
con = duckdb.connect("data/randos.duckdb")
print(con.sql("SELECT * FROM sorties ORDER BY id").df().to_string())