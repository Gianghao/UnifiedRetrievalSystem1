"""Does a citation of a recording jump to the right second? The app before, Whisper with the fix, and Zipformer.

Builds the recordings in timestamp_recordings.py with the macOS Vietnamese voice, so the start of every sentence is
known. Transcribes them with the app's own code (tools/audio-transcription), the first version from git.
A jump is good when playback starts at most 5 s before the answer sentence and at most 1 s after it.
  1. right segment: jump to the segment that holds the answer sentence. Tests the timestamps alone.
     every sentence: the same for all sentences, so it also covers the first words of a recording.
  2. searched: ask the question over all recordings plus 10,000 chat messages, with the app's keyword search.
Needs macOS `say`, tools/audio-transcription/requirements.txt, and for 2. the bm25-bench container and psycopg.
Run: python timestamp_bench.py WORK_DIR > timestamp_result.json   (tables go to stderr; WORK_DIR keeps audio and model)
"""
import difflib, hashlib, importlib.util, json, re, statistics, subprocess, sys, wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from timestamp_recordings import HELD_OUT, RANDOM, TUNED

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools/audio-transcription"
OLD_COMMIT = "5a38642"      # main before this change
RATE = 16000
RECORDINGS = {**TUNED, **HELD_OUT, **RANDOM}
EARLY, LATE = 5.0, 1.0


def build(name, folder):
    """Write folder/name.wav and return its duration and sentence times."""
    r, parts, at, sentences = RECORDINGS[name], [], 0, []

    def add(samples):
        nonlocal at
        parts.append(samples)
        at += len(samples)

    add(np.zeros(int(r["lead"] * RATE), np.float32))
    for i, text in enumerate(r["sentences"]):
        spoken = folder / f"{name}.sentence.wav"
        subprocess.run(["say", "-v", "Linh", "-r", str(r["rate"]), "-o", str(spoken), "--file-format=WAVE",
                        f"--data-format=LEI16@{RATE}", text], check=True)
        with wave.open(str(spoken)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        spoken.unlink()
        loud = np.flatnonzero(np.abs(x) > 0.01)
        start = at
        add(x[int(loud[0]):int(loud[-1]) + 1])
        sentences.append({"start": round(start / RATE, 2), "end": round(at / RATE, 2), "text": text})
        add(np.zeros(int(r.get("pause_after", {}).get(i, r["gap"]) * RATE), np.float32))
    y = np.concatenate(parts)
    y = np.clip(y + np.random.default_rng(7).normal(0, r["noise"], len(y)), -1, 1)
    with wave.open(str(folder / f"{name}.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes((y * 32767).astype(np.int16).tobytes())
    return {"duration": round(len(y) / RATE, 2), "sentences": sentences}


def transcribe(code, name, work):
    """Segments from one version of the transcriber, with the worker's settings. Cached by code and audio."""
    audio = work / f"{name}.wav"
    zipformer = code.name == "transcribe_vietnamese.py"
    source = code.read_bytes() + ((TOOLS / "transcribe_audio.py").read_bytes() if zipformer else b"")
    cached = work / f"{hashlib.sha256(source + audio.read_bytes()).hexdigest()}.json"
    if cached.exists():
        return json.loads(cached.read_text())
    sys.path.insert(0, str(TOOLS))
    spec = importlib.util.spec_from_file_location("transcriber", code)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        if zipformer:
            document = module.transcribe_vietnamese(audio, source_id=name, cache_dir=work / "models")
        else:
            document = module.transcribe_audio(audio, source_id=name, language="auto", cache_dir=work / "models")
        found = {"segments": [[s["start_seconds"], s["end_seconds"], s["text"]] for s in document["segments"]]}
    except ValueError as error:
        found = {"error": str(error), "segments": []}
    cached.write_text(json.dumps(found, ensure_ascii=False))
    return found


def words(text):
    return re.findall(r"\w+", text.lower())


def holder(sentence, segments):
    """The segment with most of the sentence's words. Matched by text, so a wrong time cannot help it."""
    wanted = words(sentence)

    def shared(segment):
        blocks = difflib.SequenceMatcher(None, wanted, words(segment[2]), autojunk=False).get_matching_blocks()
        return sum(b.size for b in blocks), -len(words(segment[2]))
    return max(segments, key=shared, default=None)


def is_good(wait):
    return wait is not None and -LATE <= wait <= EARLY


def summary(waits):
    found = [abs(w) for w in waits if w is not None]
    return {"good": sum(map(is_good, waits)), "n": len(waits), "no_jump": waits.count(None),
            "median_off_s": round(statistics.median(found), 1) if found else None, "worst_off_s": round(max(found), 1) if found else None}


def search(transcripts):
    """{method: {(recording, i): the first 10 results as (recording, start) or None for a chat message}}"""
    import psycopg

    import chat_dataset
    from bm25_sql import B, K1, bm25_queries, prepare_sql_bm25
    from keyword_search_bench import APP_SQL, DSN, MIGRATION, TABLES

    chat, _ = chat_dataset.build(10_000)
    chunks = [(name, *segment) for name, t in transcripts.items() for segment in t["segments"]]
    files = {name: len(chat) + i for i, name in enumerate(transcripts)}
    out = {"app (brute force)": {}, "GIN + BM25": {}, "pg_textsearch": {}}
    with psycopg.connect(DSN, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pg_textsearch")
        with conn.transaction(force_rollback=True):
            cur.execute("CREATE SCHEMA ts_app")
            cur.execute("SET LOCAL search_path = ts_app, public")
            cur.execute(TABLES)
            with cur.copy("COPY messages (id, body) FROM STDIN") as copy:
                for row in [*enumerate(chat), *((i, "") for i in files.values())]:
                    copy.write_row(row)
            for name, i in files.items():
                cur.execute("INSERT INTO attachments VALUES (%s, %s, 'x', now() + interval '1 day')", (i, name))
            for i, (name, start, end, text) in enumerate(chunks):
                cur.execute("INSERT INTO retrieval_chunks VALUES (%s, 1, %s, %s, 'audio', NULL, %s, %s)", (i, files[name], text, start, end))
            cur.execute(MIGRATION)
            cur.execute("ANALYZE")
            cur.execute(f"""CREATE TABLE ts_app.chunks AS SELECT id, keyword_text(body) AS body FROM messages WHERE id < {len(chat)}
                            UNION ALL SELECT {len(chat)} + id, keyword_text(content) FROM retrieval_chunks""")
            cur.execute(f"CREATE INDEX chunks_bm25 ON ts_app.chunks USING bm25 (body) WITH (text_config='simple', k1={K1}, b={B})")
            size, avgdl = prepare_sql_bm25(cur, "ts_app", "simple")
            sql = bm25_queries("ts_app", "simple", "ts_app.chunks_bm25")
            params = {"n": size, "avgdl": avgdl, "k1": K1, "b": B, "k": 10}

            def place(i):
                return chunks[i][:2] if i >= 0 else None
            for name in transcripts:
                for i, (question, _) in enumerate(RECORDINGS[name]["questions"]):
                    rows = cur.execute(APP_SQL, {"q": question, "fold": False}).fetchall()[:10]
                    out["app (brute force)"][name, i] = [place(int(r[0][6:]) if r[0].startswith("chunk:") else -1) for r in rows]
                    text = cur.execute("SELECT keyword_text(%s)", (question,)).fetchone()[0]
                    for method, key in (("GIN + BM25", "bm25_fts"), ("pg_textsearch", "bm25")):
                        out[method][name, i] = [place(r[0] - len(chat)) for r in cur.execute(sql[key], {**params, "q": text}).fetchall()]
    return out


def main(work):
    work.mkdir(parents=True, exist_ok=True)
    old = work / "old_transcriber.py"
    old.write_text(subprocess.run(["git", "show", f"{OLD_COMMIT}:tools/audio-transcription/transcribe_audio.py"], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    versions = {"before": old, "Whisper + fix": TOOLS / "transcribe_audio.py", "Zipformer": TOOLS / "transcribe_vietnamese.py"}
    with ProcessPoolExecutor(4) as pool:    # 2 threads each, as in the app
        truth = dict(zip(RECORDINGS, pool.map(build, RECORDINGS, [work] * len(RECORDINGS))))
        jobs = {(v, n): pool.submit(transcribe, code, n, work) for v, code in versions.items() for n in RECORDINGS}
        transcripts = {v: {n: jobs[v, n].result() for n in RECORDINGS} for v in versions}

    result = {"rule": f"good = starts at most {EARLY:g} s before and {LATE:g} s after the answer sentence", "right_segment": {}, "every_sentence": {}, "searched": {}, "text_found": {}}
    groups = {"tuned": TUNED, "held_out": HELD_OUT, "random": RANDOM, "all": RECORDINGS}
    starts = {(n, i): truth[n]["sentences"][s]["start"] for n, r in RECORDINGS.items() for i, (_, s) in enumerate(r["questions"])}

    def add(section, label, waits):
        found = {g: [w for (n, _), w in waits.items() if n in names] for g, names in groups.items()}
        result[section][label] = {g: summary(w) for g, w in found.items() if w}

    add("right_segment", "always 0:00", starts)
    for version, found in transcripts.items():
        waits, holders = {}, {}
        for name, r in RECORDINGS.items():
            for i, (_, s) in enumerate(r["questions"]):
                hit = holder(truth[name]["sentences"][s]["text"], found[name]["segments"])
                holders[name, i] = (name, hit[0]) if hit else "rejected recording"
                waits[name, i] = round(starts[name, i] - hit[0], 2) if hit else None
        add("right_segment", version, waits)
        every = {}
        for name in RECORDINGS:
            for i, sentence in enumerate(truth[name]["sentences"]):
                hit = holder(sentence["text"], found[name]["segments"])
                every[name, i] = round(sentence["start"] - hit[0], 2) if hit else None
        add("every_sentence", version, every)
        for method, tops in search({n: t for n, t in found.items() if RECORDINGS[n]["questions"]}).items():
            def wait(key, place):
                return round(starts[key] - place[1], 2) if place and place[0] == key[0] else None
            add("searched", f"{version}, {method}, first result", {k: wait(k, (t or [None])[0]) for k, t in tops.items()})
            add("searched", f"{version}, {method}, any of top 10", {k: next((w for w in (wait(k, p) for p in t) if is_good(w)), None) for k, t in tops.items()})
            result["text_found"][f"{version}, {method}"] = {
                "first": sum(t[:1] == [holders[k]] for k, t in tops.items()), "top_10": sum(holders[k] in t for k, t in tops.items()), "n": len(tops)}
    result["truth"], result["transcripts"] = truth, transcripts
    print(json.dumps(result, ensure_ascii=False, indent=1))
    for section in ("right_segment", "every_sentence", "searched"):
        print(f"\n{section}: good jumps", file=sys.stderr)
        for label, s in result[section].items():
            print(f"  {label:44}" + "".join(f"{g} {x['good']}/{x['n']}  " for g, x in s.items())
                  + f"median off {s['all']['median_off_s']} s, worst {s['all']['worst_off_s']} s", file=sys.stderr)
    print("\ntext_found: segment with the answer is returned", file=sys.stderr)
    for label, s in result["text_found"].items():
        print(f"  {label:44}first {s['first']}/{s['n']}  top 10 {s['top_10']}/{s['n']}", file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
