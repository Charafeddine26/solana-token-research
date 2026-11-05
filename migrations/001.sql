BEGIN;
CREATE TABLE cohorts(name TEXT PRIMARY KEY,target INTEGER NOT NULL,started REAL NOT NULL);
CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE runs(id INTEGER PRIMARY KEY,cohort TEXT,started REAL,heartbeat REAL,ended REAL,state TEXT,reason TEXT);
CREATE TABLE gaps(id INTEGER PRIMARY KEY,run INTEGER,started REAL,ended REAL,reason TEXT);
CREATE TABLE feed(id INTEGER PRIMARY KEY,run INTEGER,received REAL,payload TEXT);
CREATE TABLE discoveries(mint TEXT PRIMARY KEY,cohort TEXT,feed INTEGER,received REAL,name TEXT,signature TEXT,curve_hint TEXT,decision TEXT);
CREATE TABLE tokens(mint TEXT PRIMARY KEY REFERENCES discoveries,cohort TEXT,signature TEXT,curve TEXT,curve_ata TEXT,creator TEXT,
 chain_time INTEGER,slot INTEGER,tx_index INTEGER,decimals INTEGER,variant TEXT,quote TEXT,created_received REAL,
 state TEXT DEFAULT 'pending',coverage TEXT DEFAULT 'unknown',reason TEXT DEFAULT 'Awaiting verified history',verified_at REAL,progress TEXT);
CREATE INDEX token_work ON tokens(cohort,state);
CREATE TABLE usage(id INTEGER PRIMARY KEY,method TEXT,key TEXT,started REAL,credits INTEGER,status TEXT,http_status INTEGER,rpc_code INTEGER);
CREATE TABLE cache(key TEXT PRIMARY KEY,method TEXT,params TEXT,received REAL,result TEXT,usage INTEGER REFERENCES usage);
CREATE TABLE history(mint TEXT,scope TEXT,page INTEGER,cache_key TEXT REFERENCES cache,cursor TEXT,count INTEGER,next_cursor TEXT,
 PRIMARY KEY(mint,scope,page));
CREATE TABLE txs(signature TEXT PRIMARY KEY,slot INTEGER,tx_index INTEGER,chain_time INTEGER,received REAL,failed INTEGER,payload TEXT);
CREATE TABLE token_txs(mint TEXT,signature TEXT REFERENCES txs,scope TEXT,received REAL,PRIMARY KEY(mint,signature,scope));
CREATE TABLE events(mint TEXT,signature TEXT REFERENCES txs,identity TEXT,ordinal INTEGER,kind TEXT,received REAL,version TEXT,detail TEXT,
 PRIMARY KEY(mint,signature,identity,version));
CREATE TABLE context(id INTEGER PRIMARY KEY,mint TEXT,kind TEXT,url TEXT,published REAL,received REAL,precision TEXT,claim TEXT,confidence TEXT);
CREATE TABLE wallet_labels(id INTEGER PRIMARY KEY,address TEXT,label TEXT,source TEXT,confidence TEXT,received REAL,published REAL);
CREATE TABLE paper(id INTEGER PRIMARY KEY,mint TEXT,decision REAL,features TEXT,position_lamports TEXT,entry_delay REAL,exit_delay REAL,
 fee_assumptions TEXT,price_source TEXT,exit_rule TEXT,strategy_version TEXT,recorded REAL,
 outcome_status TEXT DEFAULT 'unavailable',missing_reason TEXT DEFAULT 'No verified executable quotes',net_lamports TEXT CHECK(net_lamports IS NULL));
PRAGMA user_version=1;
COMMIT;
