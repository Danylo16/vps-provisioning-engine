import sqlite3
from contextlib import contextmanager


class Engine:
    def __init__(self, path):
        self.path = path
        with self.tx() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS account(
                    id INTEGER PRIMARY KEY,
                    balance INTEGER NOT NULL CHECK(balance>=0));
                INSERT OR IGNORE INTO account VALUES(1,10000);
                CREATE TABLE IF NOT EXISTS ips(ip TEXT PRIMARY KEY, owner TEXT UNIQUE);
                CREATE TABLE IF NOT EXISTS orders(
                    id TEXT PRIMARY KEY, price INTEGER NOT NULL,
                    ip TEXT NOT NULL, state TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS vm(id TEXT PRIMARY KEY, ip TEXT UNIQUE NOT NULL);
            """)
            c.executemany('INSERT OR IGNORE INTO ips(ip) VALUES(?)',
                          [(f'192.0.2.{i}',) for i in range(10,34)])

    @contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        try:
            c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def reserve(self, key, price=1200):
        if price not in (500,1200,2400):
            raise ValueError('Invalid plan')
        with self.tx() as c:
            old = c.execute('SELECT * FROM orders WHERE id=?',(key,)).fetchone()
            if old:
                if old['price'] != price:
                    raise ValueError('Conflicting request')
                return dict(old)
            ip = c.execute('SELECT ip FROM ips WHERE owner IS NULL ORDER BY ip LIMIT 1').fetchone()
            if not ip:
                raise ValueError('No IPs')
            if not c.execute('UPDATE account SET balance=balance-? WHERE id=1 AND balance>=?',
                             (price,price)).rowcount:
                raise ValueError('Insufficient funds')
            c.execute('UPDATE ips SET owner=? WHERE ip=?',(key,ip[0]))
            c.execute('INSERT INTO orders VALUES(?,?,?,?)',(key,price,ip[0],'reserved'))
            return dict(c.execute('SELECT * FROM orders WHERE id=?',(key,)).fetchone())

    def provision(self, key, mode='normal'):
        if mode not in ('normal','timeout','error'):
            raise ValueError('Unknown mode')
        with self.tx() as c:
            o = c.execute('SELECT * FROM orders WHERE id=?',(key,)).fetchone()
            if not o:
                raise ValueError('Unknown order')
            if o['state'] != 'reserved':
                return o['state']
            exists = c.execute('SELECT 1 FROM vm WHERE id=?',(key,)).fetchone()
            if not exists and mode == 'error':
                c.execute('UPDATE account SET balance=balance+? WHERE id=1',(o['price'],))
                c.execute('UPDATE ips SET owner=NULL WHERE owner=?',(key,))
                c.execute("UPDATE orders SET state='failed' WHERE id=?",(key,))
                return 'failed'
            if not exists:
                c.execute('INSERT INTO vm VALUES(?,?)',(key,o['ip']))
                if mode == 'timeout':
                    return 'unknown'
            c.execute("UPDATE orders SET state='active' WHERE id=?",(key,))
            return 'active'

    def snapshot(self):
        with self.tx() as c:
            return {
                'available_cents': c.execute('SELECT balance FROM account').fetchone()[0],
                'orders': [dict(r) for r in c.execute('SELECT * FROM orders')],
                'vm_count': c.execute('SELECT count(*) FROM vm').fetchone()[0],
            }
