"""Keyword search of the app's ask endpoint: before, and after each fix (any-word BM25, numbers, accents).

Runs the app's real query (KEYWORD_SQL in apps/api/src/retrieval.ts) and migration 005 on the chat dataset plus the
number questions below, then compares BM25 brute force, GIN + BM25 and pg_textsearch on the same search text.
All tables live in a transaction that is rolled back. Needs the bm25-bench container and psycopg.
Run: python keyword_search_bench.py 10000 > keyword_search_result_10k.json   (a table goes to stderr)
"""
import json, re, statistics, sys, time
from pathlib import Path

import psycopg

import chat_dataset
from bm25_sql import B, K1, bm25_queries, prepare_sql_bm25

DSN = "postgresql://postgres:bench@localhost:55434/postgres"
ROOT = Path(__file__).resolve().parent.parent
MIGRATION = (ROOT / "db/migrations/005_keyword_search.sql").read_text()
APP_SQL = re.search(r"const KEYWORD_SQL = `([^`]*)`", (ROOT / "apps/api/src/retrieval.ts").read_text()).group(1)
APP_SQL = APP_SQL.replace("$1", "1").replace("$2", "%(q)s").replace("$3", "%(fold)s")
# The ask endpoint before this change: every word of the question had to be in the message.
OLD_SQL = """SELECT id FROM messages WHERE to_tsvector('simple',body) @@ plainto_tsquery('simple',%(q)s)
ORDER BY ts_rank_cd(to_tsvector('simple',body),plainto_tsquery('simple',%(q)s)) DESC LIMIT 50"""
TABLES = """
CREATE TABLE messages(id int PRIMARY KEY, conversation_id int DEFAULT 1, body text, sent_at timestamptz DEFAULT now(), deleted_at timestamptz);
CREATE TABLE attachments(message_id int, filename text, content bytea, expires_at timestamptz);
CREATE TABLE retrieval_chunks(id int, conversation_id int, source_message_id int, content text, source_type text, page int, start_seconds float8, end_seconds float8);
"""
NO_NUMBERS = """CREATE OR REPLACE FUNCTION keyword_text(source text) RETURNS text LANGUAGE sql IMMUTABLE AS 'SELECT lower(normalize(source, NFC))';"""

# (message, decoy with another number, question). The number is spelled out on one side only. Written by hand for this
# benchmark; several phrases come from the team's ASR transcripts.
NUMBERS = [
    ("kho Thủ Đức nhận hai mươi thùng sơn rồi nha", "kho Thủ Đức nhận ba mươi thùng sơn rồi nha", "kho nào nhận 20 thùng sơn"),
    ("nghệ sĩ này từng giành hơn bốn mươi giải thưởng quốc tế", "nghệ sĩ này từng giành hơn năm mươi giải thưởng quốc tế", "ai giành hơn 40 giải thưởng"),
    ("trang trại tạo việc làm cho hơn hai trăm lao động", "trang trại tạo việc làm cho hơn ba trăm lao động", "trang trại nào có hơn 200 lao động"),
    ("nhạc sĩ sinh năm một chín chín ba tại Huế", "nhạc sĩ sinh năm một chín tám ba tại Huế", "nhạc sĩ nào sinh năm 1993"),
    ("mục tiêu thành phố xanh vào năm hai không ba mươi", "mục tiêu thành phố xanh vào năm hai không bốn mươi", "mục tiêu năm 2030 là gì"),
    ("lớp vẽ có mười lăm học viên đăng ký", "lớp vẽ có mười hai học viên đăng ký", "lớp nào có 15 học viên"),
    ("ho hang dat muoi hai ban tiec cuoi", "ho hang dat muoi ba ban tiec cuoi", "ai đặt 12 bàn tiệc cưới"),
    ("nha xe con hai muoi lam cho trong", "nha xe con hai muoi bay cho trong", "nhà xe còn 25 chỗ trống không"),
    ("đoàn từ thiện phát 60 phần quà cho bé", "đoàn từ thiện phát 70 phần quà cho bé", "ai phát sáu mươi phần quà"),
    ("vườn nhãn có 350 gốc đang ra hoa", "vườn nhãn có 250 gốc đang ra hoa", "vườn nào có ba trăm năm mươi gốc"),
    ("tòa nhà đó xây năm 1978 lận", "tòa nhà đó xây năm 1968 lận", "tòa nhà nào xây năm một nghìn chín trăm bảy mươi tám"),
    ("chị thu ngân đếm được 105 vé số", "chị thu ngân đếm được 115 vé số", "ai đếm được một trăm linh năm vé số"),
    ("đội bóng thuê sân số 7 chiều nay", "đội bóng thuê sân số 8 chiều nay", "đội bóng thuê sân số bảy phải không"),
    ("đám giỗ nội dời qua thứ 5 tuần tới", "đám giỗ nội dời qua thứ 6 tuần tới", "đám giỗ nội có phải thứ năm không"),
    ("anh thợ báo giá 45 nghìn một mét dây", "anh thợ báo giá 35 nghìn một mét dây", "tho nao bao gia bon muoi lam nghin"),
    ("thu vien nhan 80 cuon sach cu", "thu vien nhan 90 cuon sach cu", "thư viện nhận tám mươi cuốn sách phải không"),
]


def main(n):
    corpus, queries = chat_dataset.build(n)
    warmup = [q["text"] for q in queries if q["type"] == "warmup"]
    questions = [(q["type"], q["text"], q["gold"]) for q in queries if q["type"] not in ("warmup", "unanswerable")]
    for message, decoy, question in NUMBERS:
        questions.append(("number_form", question, len(corpus)))
        corpus += [message, decoy]
    folds = {text: not chat_dataset._HAS_DIAC.search(text) for _, text, _ in questions}
    folds.update({text: False for text in warmup})
    result = {"chunks": len(corpus), "questions": len(questions), "methods": {}}

    with psycopg.connect(DSN, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pg_textsearch")
        with conn.transaction(force_rollback=True):
            def app_tables(schema, numbers):
                cur.execute(f"CREATE SCHEMA {schema}")
                cur.execute(f"SET LOCAL search_path = {schema}, public")
                cur.execute(TABLES)
                with cur.copy("COPY messages (id, body) FROM STDIN") as copy:
                    for row in enumerate(corpus):
                        copy.write_row(row)
                functions, columns = MIGRATION.split("-- Stored, because")
                cur.execute(functions + ("" if numbers else NO_NUMBERS))
                cur.execute("-- " + columns)
                cur.execute("ANALYZE messages")

            def app(fold):
                def search(q):
                    cur.execute(APP_SQL, {"q": q, "fold": fold(q)})
                    return [int(row[0].split(":")[1]) for row in cur.fetchall()]
                return search

            def measure(name, search):
                for q in warmup:
                    search(q)
                ranks, ms, tops = [], [], []
                for _, q, gold in questions:
                    started = time.perf_counter()
                    ids = search(q)
                    ms.append((time.perf_counter() - started) * 1000)
                    tops.append(ids[:10])
                    ranks.append(ids.index(gold) + 1 if gold in ids[:10] else 0)
                by_type = {}
                for kind in [*dict.fromkeys(t for t, _, _ in questions), "all"]:
                    r = [rank for rank, (t, _, _) in zip(ranks, questions) if kind in (t, "all")]
                    by_type[kind] = {"n": len(r), "recall_at_10": round(sum(x > 0 for x in r) / len(r), 3),
                                     "top_1": round(sum(x == 1 for x in r) / len(r), 3),
                                     "mrr_at_10": round(sum(1 / x for x in r if x) / len(r), 3)}
                ms.sort()
                result["methods"][name] = {"quality": by_type, "p50_ms": round(statistics.median(ms), 1),
                                           "p95_ms": round(ms[round(0.95 * (len(ms) - 1))], 1)}
                return tops

            app_tables("kw_plain", numbers=False)
            cur.execute("CREATE INDEX ON messages USING gin (to_tsvector('simple', body))")   # migration 003 has it
            measure("before", lambda q: [r[0] for r in cur.execute(OLD_SQL, {"q": q}).fetchall()])
            measure("any word + BM25", app(lambda q: False))
            app_tables("kw_app", numbers=True)
            measure("+ numbers", app(lambda q: False))
            brute = measure("+ accents (app now, brute force)", app(folds.get))

            # Same search text through the two indexed methods: one accented and one accent-free copy.
            sql = {}
            for fold, schema in ((False, "kw_acc"), (True, "kw_fold")):
                text = "fold_accents(keyword_text(body))" if fold else "keyword_text(body)"
                cur.execute(f"CREATE SCHEMA {schema}")
                cur.execute(f"CREATE TABLE {schema}.chunks AS SELECT id, {text} AS body FROM messages")
                cur.execute(f"CREATE INDEX chunks_bm25 ON {schema}.chunks USING bm25 (body) WITH (text_config='simple', k1={K1}, b={B})")
                size, avgdl = prepare_sql_bm25(cur, schema, "simple")
                cur.execute(f"ANALYZE {schema}.chunks")
                cur.execute(f"ANALYZE {schema}.df")
                sql[fold] = bm25_queries(schema, "simple", f"{schema}.chunks_bm25"), {"n": size, "avgdl": avgdl, "k1": K1, "b": B, "k": 50}

            def indexed(method):
                def search(q):
                    statements, params = sql[folds[q]]
                    text = cur.execute("SELECT keyword_text(%s)", (q,)).fetchone()[0]
                    return [r[0] for r in cur.execute(statements[method], {**params, "q": text}).fetchall()]
                return search

            for name, method in (("GIN + BM25", "bm25_fts"), ("pg_textsearch", "bm25")):
                tops = measure(name, indexed(method))
                result["methods"][name]["same_top_1_as_brute_force"] = sum(a[:1] == b[:1] for a, b in zip(tops, brute))
                result["methods"][name]["mean_top_10_overlap"] = round(
                    sum(len(set(a) & set(b)) / max(len(b), 1) for a, b in zip(tops, brute)) / len(brute), 3)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    for name, m in result["methods"].items():
        q = m["quality"]
        print(f"{name:34} all {q['all']['recall_at_10']:.3f}  no accents {q['no_diacritics']['recall_at_10']:.3f}  "
              f"numbers {q['number_form']['recall_at_10']:.3f} (top-1 {q['number_form']['top_1']:.3f})  "
              f"p50 {m['p50_ms']} ms  p95 {m['p95_ms']} ms", file=sys.stderr)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10_000)
