"""One BM25 formula in SQL, three candidate strategies (shared by strategies_bench and bm25_scale_bench).

Same tokenizer config, k1=1.2, b=0.75 and global IDF ln(1 + (N - df + 0.5)/(df + 0.5)) everywhere:
  bm25_bruteforce  scores every chunk that shares a term (no index filter)
  bm25_fts         GIN index on tsvector, `@@` OR-tsquery prefilter, then the same BM25 on matching rows only
  bm25             pg_textsearch index method
Bruteforce and fts return identical rankings: the join on query terms already drops rows with score 0.
Tables: {schema}.chunks(id, body, tsv, dl) and {schema}.df(term, df); pg_textsearch needs {schema}.chunks_bm25.
"""
K1, B = 1.2, 0.75


def bm25_queries(schema, ts_config, index=None):
    """SQL per method; params: q, k, n, avgdl, k1, b. ts_config comes from code constants, never user input."""
    cfg = f"'{ts_config}'::regconfig"
    chunks, df = f"{schema}.chunks", f"{schema}.df"
    bm25 = f"""
WITH q AS (SELECT DISTINCT lexeme AS term FROM unnest(to_tsvector({cfg}, %(q)s))),
qi AS (SELECT q.term, ln(1 + (%(n)s - df.df + 0.5) / (df.df + 0.5)) AS idf FROM q JOIN {df} df USING (term))
SELECT c.id, sum(qi.idf * u.tf * (%(k1)s + 1) / (u.tf + %(k1)s * (1 - %(b)s + %(b)s * c.dl / %(avgdl)s))) AS score
FROM {chunks} c
CROSS JOIN LATERAL (SELECT lexeme, array_length(positions, 1) AS tf FROM unnest(c.tsv)) u
JOIN qi ON qi.term = u.lexeme
WHERE {{filter}}
GROUP BY c.id ORDER BY score DESC, c.id LIMIT %(k)s"""
    or_query = f"(SELECT string_agg(quote_literal(lexeme), ' | ')::tsquery FROM unnest(to_tsvector({cfg}, %(q)s)))"
    out = {"bm25_bruteforce": bm25.format(filter="true"),
           "bm25_fts": bm25.format(filter=f"c.tsv @@ {or_query}"),
           "fts_candidates": f"SELECT count(*) FROM {chunks} c WHERE c.tsv @@ {or_query}"}
    if index:  # non-matching rows score exactly 0 (matches are negative): keep only matches, after LIMIT
        # inner ORDER BY s only (+ LIMIT) keeps the index top-k pushdown; outer `, id` orders ties like brute force
        # shortcut: ties straddling the overfetch window (k*2+50) can still be cut arbitrarily; raise overfetch if exact tie-breaks matter
        out["bm25"] = (f"SELECT id, -s FROM (SELECT id, body <@> to_bm25query(%(q)s, '{index}') AS s FROM {chunks} c WHERE true "
                       "ORDER BY s LIMIT %(k)s * 2 + 50) t WHERE s < 0 ORDER BY s, id LIMIT %(k)s")
        # one conversation: `+ 0` stops the planner using the bm25 ordered scan, so it pre-filters on conv_id (btree)
        out["bm25_scoped"] = (f"SELECT id, -s FROM (SELECT id, body <@> to_bm25query(%(q)s, '{index}') AS s FROM {chunks} c "
                              f"WHERE c.conv_id = %(conv)s ORDER BY (body <@> to_bm25query(%(q)s, '{index}')) + 0, id "
                              "LIMIT %(k)s) t WHERE s < 0 ORDER BY s, id")
    return out


def prepare_sql_bm25(cur, schema, ts_config):
    """Add tsv/dl columns, the df table and the GIN index to an existing {schema}.chunks(id, body)."""
    chunks = f"{schema}.chunks"
    cur.execute(f"ALTER TABLE {chunks} ADD tsv tsvector, ADD dl int")
    cur.execute(f"UPDATE {chunks} SET tsv = to_tsvector('{ts_config}'::regconfig, body)")
    cur.execute(f"UPDATE {chunks} SET dl = (SELECT coalesce(sum(array_length(positions, 1)), 0) FROM unnest(tsv))")
    cur.execute(f"CREATE TABLE {schema}.df AS SELECT word AS term, ndoc AS df FROM ts_stat('SELECT tsv FROM {chunks}')")
    cur.execute(f"CREATE INDEX ON {chunks} USING gin (tsv)")
    cur.execute(f"SELECT count(*), coalesce(avg(dl), 1) FROM {chunks}")
    n, avgdl = cur.fetchone()
    return n, float(avgdl)


def build_sql_bm25(cur, schema, ts_config):
    """Rankers (query, k) -> ids for bm25_bruteforce / bm25_fts, plus fts_candidates(query) -> rows passing @@."""
    n, avgdl = prepare_sql_bm25(cur, schema, ts_config)
    cur.execute(f"ANALYZE {schema}.chunks")
    cur.execute(f"ANALYZE {schema}.df")
    queries = bm25_queries(schema, ts_config)

    def ranker(sql):
        def search(q, k):
            cur.execute(sql, {"q": q, "k": k, "n": n, "avgdl": avgdl, "k1": K1, "b": B})
            return [row[0] for row in cur.fetchall()]
        return search

    def fts_candidates(q):
        cur.execute(queries["fts_candidates"], {"q": q})
        return cur.fetchone()[0]

    return {"bm25_bruteforce": ranker(queries["bm25_bruteforce"]), "bm25_fts": ranker(queries["bm25_fts"]),
            "fts_candidates": fts_candidates}
