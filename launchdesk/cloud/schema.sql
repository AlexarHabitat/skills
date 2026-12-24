CREATE TABLE chunks(k TEXT, n INTEGER, rev TEXT, data TEXT, bytes INTEGER, PRIMARY KEY(k,n));
CREATE INDEX stats ON chunks(k,bytes);
