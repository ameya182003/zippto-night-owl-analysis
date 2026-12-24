import duckdb,re,sys
con=duckdb.connect('outputs/zippto.duckdb')
f=sys.argv[1]
for blk in re.split(r'(?m)^-- @',open(f).read())[1:]:
    head,_,sql=blk.partition('\n'); print('==',head.split('|')[0].strip(), head.split('|')[1])
    print(con.sql(sql.strip().rstrip(';')).df().to_string(index=False),'\n')
