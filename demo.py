"""Reproducible, offline marketing attribution example. No actual portal credentials."""
from pathlib import Path
import sqlite3

def sample():
    db=sqlite3.connect(':memory:')
    db.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE ads(day TEXT,account TEXT,campaign TEXT,cost INTEGER);
    CREATE TABLE leads(id INTEGER PRIMARY KEY,day TEXT,account TEXT NOT NULL,campaign TEXT NOT NULL);
    CREATE TABLE deals(id INTEGER PRIMARY KEY,day TEXT,lead INTEGER NOT NULL REFERENCES leads);
    CREATE TABLE ledger(id INTEGER PRIMARY KEY,day TEXT,deal INTEGER NOT NULL REFERENCES deals,amount INTEGER);
    INSERT INTO ads VALUES ('2026-12-04','A','48152',12000),('2026-12-04','B','48152',3000);
    INSERT INTO leads VALUES (501,'2026-12-04','A','48152'),(502,'2026-12-04','A','48152'),
      (503,'2026-12-04','A','48152'),(504,'2026-12-04','unknown','unknown');
    INSERT INTO deals VALUES (700,'2026-12-04',501),(701,'2026-12-05',501),(702,'2026-12-04',504);
    INSERT INTO ledger VALUES (1,'2026-12-05',700,20000),(2,'2026-12-06',700,10000),
      (3,'2026-12-07',700,-5000),(4,'2026-12-06',702,8000),(5,'2026-12-20',701,9000);
    """)
    return db

def report(db, asof='2026-12-11'):
    sql=Path(__file__).with_name('report.sql').read_text()
    return db.execute(sql,{'first':'2026-12-04','last':'2026-12-04','asof':asof}).fetchall()

def naive(db):
    return db.execute("SELECT SUM(cost) FROM ads JOIN leads USING(day,account,campaign) WHERE ads.account='A'").fetchone()[0]

if __name__=='__main__':
    db=sample()
    print('Incorrect spend for A, BYN:', naive(db)/100)
    print('day | account | campaign | spend BYN | leads | deals | payments less refunds BYN')
    for day,account,campaign,cost,leads,deals,net in report(db):
        print(day,account,campaign,'?' if cost is None else cost/100,leads,deals,net/100,sep=' | ')
