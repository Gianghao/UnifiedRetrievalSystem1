-- Keyword search text for Vietnamese. 004 is used by the local-embeddings branch; the two are independent.

-- Vietnamese letters without their accents ("mật khẩu" -> "mat khau").
CREATE OR REPLACE FUNCTION fold_accents(source text) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
  SELECT translate(source,
    'àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ',
    'aaaaaaaaaaaaaaaaaeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyyd')
$$;

-- Lowercased text, plus every spelled-out number again as digits: "hai mươi thùng" -> "hai mươi thùng 20".
-- Words are only added, never replaced, so a wrong guess cannot hide a message.
-- "năm" is also "year" and "tư" also "private": alone they count as 5 and 4 only after words like "thứ" or "tháng".
-- shortcut: does not read "20tr", "2 triệu rưỡi" or "năm người" (5 people); extend the word list if questions need them.
CREATE OR REPLACE FUNCTION keyword_text(source text) RETURNS text
LANGUAGE plpgsql IMMUTABLE STRICT PARALLEL SAFE AS $$
DECLARE
  -- 200.000 -> 200000
  t text := regexp_replace(lower(normalize(source, NFC)), '(?<=\d)\.(?=\d{3}(?!\d))', '', 'g');
  plain boolean := t !~ '[à-ỹ]';
  w text[] := regexp_split_to_array(regexp_replace(t, '([[:punct:]]|[“”‘’…–—])+', ' | ', 'g'), '\s+');
  -- d digit, n "năm", z "không", u digit only used after tens, T ten, M times ten, H hundred,
  -- S thousand/million/billion, L "and" (105), c word that takes a number after it
  dict jsonb := CASE WHEN plain THEN
    '{"khong":"z0","mot":"d1","hai":"d2","ba":"d3","bon":"d4","tu":"u4","nam":"n5","lam":"u5","nham":"u5","sau":"d6","bay":"d7","tam":"d8","chin":"d9",
      "muoi":"T","chuc":"M","tram":"H","nghin":"S1000","ngan":"S1000","trieu":"S1000000","ty":"S1000000000","linh":"L","le":"L",
      "thu":"c","thang":"c","quy":"c","tang":"c","lau":"c","mung":"c"}'
  ELSE
    '{"không":"z0","một":"d1","mốt":"u1","hai":"d2","ba":"d3","bốn":"d4","tư":"u4","năm":"n5","lăm":"u5","nhăm":"u5","sáu":"d6","bảy":"d7","bẩy":"d7","tám":"d8","chín":"d9",
      "mười":"T","mươi":"M","chục":"M","trăm":"H","nghìn":"S1000","ngàn":"S1000","triệu":"S1000000","tỷ":"S1000000000","tỉ":"S1000000000","linh":"L","lẻ":"L",
      "thứ":"c","tháng":"c","quý":"c","tầng":"c","lầu":"c","mùng":"c","mồng":"c"}'
  END;
  k text[];                -- kind of each word, '' for ordinary words
  v bigint[];              -- its value
  i int := 1;
  total bigint; part bigint; tens bigint; previous_scale bigint;
  found text := '';
BEGIN
  SELECT array_agg(coalesce(left(dict->>x, 1), '') ORDER BY o), array_agg(nullif(substr(dict->>x, 2), '')::bigint ORDER BY o)
    INTO k, v FROM unnest(w) WITH ORDINALITY AS words(x, o);
  IF array_to_string(k, '') !~ '[^cLSHM]' THEN RETURN t; END IF;

  -- Without accents "mười", "mươi" and "muối" look the same: after a digit it is tens, before a digit it is ten.
  IF plain THEN
    FOR j IN 1..cardinality(k) LOOP
      IF w[j] = 'muoi' THEN
        k[j] := CASE WHEN k[j-1] IN ('d','n') THEN 'M' WHEN k[j+1] IN ('d','u') OR k[j-1] = 'c' THEN 'T' ELSE '' END;
      END IF;
    END LOOP;
  END IF;

  WHILE i <= cardinality(k) LOOP
    total := NULL; previous_scale := NULL;
    LOOP                   -- one round per thousand/million/billion group
      part := NULL; tens := NULL;
      IF k[i] IN ('d','n','z') AND k[i+1] = 'H' THEN part := v[i] * 100; i := i + 2; END IF;
      IF k[i] = 'T' THEN tens := 10; i := i + 1;
      ELSIF k[i] IN ('d','n') AND k[i+1] = 'M' THEN tens := v[i] * 10; i := i + 2;
      ELSIF k[i] IN ('d','n') AND coalesce(k[i+2], '') NOT IN ('M','H')
        AND ((k[i+1] = 'u' AND NOT plain) OR (k[i+1] IN ('d','u') AND coalesce(part, total) IS NOT NULL))
        THEN tens := v[i] * 10; i := i + 1;                                -- "tám chín" (89), "hai tư" (24)
      ELSIF k[i] = 'L' AND coalesce(part, total) IS NOT NULL AND k[i+1] IN ('d','u','n') THEN
        part := coalesce(part, 0) + v[i+1]; i := i + 2;                    -- "linh năm" (05)
      ELSIF k[i] = 'd' AND part IS NULL AND k[i+1] = 'S' THEN part := v[i]; i := i + 1;
      ELSIF k[i] = 'n' AND part IS NULL AND k[i+1] = 'S' THEN part := v[i]; i := i + 1;
      END IF;
      IF tens IS NOT NULL THEN
        part := coalesce(part, 0) + tens;
        IF k[i] IN ('d','u') AND coalesce(k[i+1], '') NOT IN ('M','H') THEN part := part + v[i]; i := i + 1; END IF;
      END IF;
      EXIT WHEN part IS NULL;
      IF k[i] = 'S' AND v[i] < coalesce(previous_scale, v[i] + 1) THEN
        found := found || ' ' || part;                                     -- "hai mươi triệu" also matches "20 triệu"
        total := coalesce(total, 0) + part * v[i]; previous_scale := v[i]; i := i + 1;
      ELSE
        total := coalesce(total, 0) + part;
        EXIT;
      END IF;
    END LOOP;

    IF total IS NOT NULL THEN
      found := found || ' ' || total;
    ELSIF ((k[i] = 'd' AND v[i] = 1 AND k[i+1] = 'd' AND v[i+1] = 9) OR (k[i] = 'd' AND v[i] = 2 AND k[i+1] = 'z'))
      AND k[i+2] IN ('d','n','z') AND k[i+3] IN ('d','n','z','u','M') THEN  -- years read digit by digit: "hai không ba mươi" (2030)
      total := (v[i] * 10 + v[i+1]) * 100 + v[i+2] * 10;
      IF k[i+3] <> 'M' THEN total := total + v[i+3]; i := i + 4;
      ELSIF k[i+4] IN ('d','u') THEN total := total + v[i+4]; i := i + 5;
      ELSE i := i + 4;
      END IF;
      found := found || ' ' || total;
    ELSE
      IF (k[i] = 'd' AND (NOT plain OR w[i] IN ('mot','hai','ba'))) OR (k[i] IN ('d','n','u') AND k[i-1] = 'c') THEN
        found := found || ' ' || v[i];
      END IF;
      i := i + 1;
    END IF;
  END LOOP;
  RETURN t || found;
END
$$;

-- Stored, because every question scores the whole conversation.
ALTER TABLE messages ADD COLUMN IF NOT EXISTS keywords tsvector
  GENERATED ALWAYS AS (to_tsvector('simple', keyword_text(body))) STORED;
ALTER TABLE retrieval_chunks ADD COLUMN IF NOT EXISTS keywords tsvector
  GENERATED ALWAYS AS (to_tsvector('simple', keyword_text(content))) STORED;
