import sqlite3
conn = sqlite3.connect('output/barbershops_casablanca.db')
tables = [row[0] for row in conn.execute('SELECT name FROM sqlite_master WHERE type="table"').fetchall()]
print('Tables:', tables)
if 'barbershops' in tables:
    count = conn.execute('SELECT COUNT(*) FROM barbershops').fetchone()[0]
    print('Barbershops count:', count)
    # Check a sample record
    sample = conn.execute('SELECT id, name FROM barbershops LIMIT 1').fetchone()
    if sample:
        print('Sample record:', sample)
else:
    print('No barbershops table found')
conn.close()