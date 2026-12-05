"""Build the DRAFT question file from the ViVoice reference texts + C0 ASR transcripts.

python -I build_draft.py <dir with manifest.json and *_C0_*.json> <out.jsonl>

Gold window = the ASR segments (clean C0 run) that cover the fact phrase, found by
aligning the reference syllables to the ASR syllables. This is PROVISIONAL: the ASR
text is wrong in places and nobody has listened yet. Each row records how well the
fact phrase aligned (match_ratio) so weak rows can be checked first.
"""
import difflib, glob, json, os, re, sys, unicodedata

# (script, query, fact phrase copied from the reference text, fact_type)
Q = [
 ("0000", "Những nghệ sĩ nào góp mặt trong chương trình Gặp nhau cuối năm – Táo quân?", "Nghệ sĩ nhân dân Quốc Khánh, Nghệ sĩ nhân dân Tự Long, Nghệ sĩ ưu tú Chí Trung, Nghệ sĩ ưu tú Quang Thắng, nghệ sĩ Vân Dung và nghệ sĩ Trung Ruồi", "name"),
 ("0000", "Các nghệ sĩ trong dàn Táo thường xuyên góp mặt trên kênh nào của Đài Truyền hình Việt Nam?", "đặc biệt là trên kênh VTV3", "name"),
 ("0002", "Nghệ sĩ piano Iulian Ochescu sinh năm nào và ở đâu?", "sinh năm 1993 tại Bucharest", "number"),
 ("0002", "Nữ họa sĩ Văn Dương Thành đã tổ chức bao nhiêu triển lãm cá nhân?", "hơn 115 triển lãm cá nhân", "number"),
 ("0004", "Bác biểu dương nhân dân thành phố Hải Phòng đã thực hiện được mấy việc có kết quả rõ?", "sáu việc có kết quả tương đối rõ", "number"),
 ("0004", "Phong trào rèn luyện thân thể của thanh niên mang khẩu hiệu gì?", "khỏe vì nước kiến thiết quốc gia", "other"),
 ("0005", "Cuộc thi vẽ tranh Ngôi nhà mơ ước năm 2026 có chủ đề gì?", "Đô thị xanh hạnh phúc", "other"),
 ("0005", "Hiệu trưởng Trường Tiểu học Bùi Quốc Khái tên là gì?", "nữ họa sĩ Nguyễn Thị Thúy Hường", "name"),
 ("0006", "Dịp nào đang đến gần khiến không khí làng cổ Hùng Lô nhộn nhịp hơn?", "dịp Giỗ Tổ Hùng Vương đang đến gần", "date"),
 ("0006", "Làng cổ Hùng Lô đón du khách thưởng thức loại hình nghệ thuật nào?", "Thưởng thức hát Xoan", "other"),
 ("0008", "Đêm qua Bác Hồ nghỉ tại đâu ở Hải Phòng?", "Bác Hồ nghỉ tại trường học của nữ sinh trong ngõ Nghè", "name"),
 ("0008", "Bác lần lượt tiếp những đoàn nào ở Hải Phòng?", "Hòn Gai, Quảng Yên, rồi Kiến An, đến đoàn chủ nhà Hải Phòng", "name"),
 ("0010", "Món gì ăn với canh rau tập tàng được khen là ngon tuyệt?", "cá bống kho khô, rắc tiêu", "name"),
 ("0010", "Vì sao lần trước con đánh vỡ cả chồng bát?", "chỉ vì xếp trên to dưới nhỏ", "other"),
 ("0016", "Cháu Thanh là con gái đầu lòng của anh chị nào?", "con gái đầu lòng của anh chị nho Sắc, cháu ngoại thầy tú Hoàng", "name"),
 ("0016", "Ông già mù gẩy loại đàn nào cho bà con nghe?", "Tiếng đàn bầu réo rắt", "other"),
 ("0017", "Vua Quang Trung đại phá quân Thanh vào mùa xuân năm nào?", "Mùa xuân 1789", "date"),
 ("0017", "Bài thơ nào của Nguyễn Gia Thiều được Trần Danh Án diễn giải ra Hán văn?", "bài thơ “Khóc Thị Bằng”", "name"),
 ("0021", "Hà Nội đặt mục tiêu trở thành thành phố xanh bền vững vào năm nào?", "vào năm 2030", "date"),
 ("0021", "Lưu lượng xe cá nhân chạy xăng ở nội đô giảm bao nhiêu phần trăm?", "đã giảm 15%", "number"),
 ("0024", "Anh được nghỉ ở đâu một vài ngày để củng cố cho anh em vào B sâu?", "được nghỉ ở Quảng Bình một vài ngày", "name"),
 ("0024", "Mỗi lần nổ súng ở đâu thì mẹ lại thở dài?", "Cứ mỗi lần nổ súng ở Hàm Rồng", "name"),
 ("0030", "Câu nào nói về thương cảng Phố Hiến thời xưa?", "Thứ nhất Kinh kỳ, thứ nhì Phố Hiến", "other"),
 ("0030", "Nông dân Hưng Yên áp dụng công nghệ nào để truy xuất nguồn gốc cây nhãn?", "công nghệ VietGAP và gắn mã QR", "code"),
 ("0047", "Kỹ thuật luyến láy nào của Quan họ được giữ đúng chuẩn mực của các cụ?", "vang, rền, nền, nảy", "other"),
 ("0047", "Em phối lại Quan họ trên nền nhạc thể loại nào?", "trên nền nhạc Lo-fi", "other"),
 ("0053", "Năm nay ứng dụng công nghệ gì để người dân tìm hiểu lịch sử 18 đời Vua Hùng?", "ứng dụng thực tế ảo", "number"),
 ("0053", "Những phường Xoan gốc nào được nhắc tới ở Phú Thọ?", "An Thái, Phù Đức", "name"),
 ("0066", "Trang trại ở miền Trung tạo việc làm cho hơn bao nhiêu lao động địa phương?", "hơn 200 lao động địa phương", "number"),
 ("0066", "Trang trại áp dụng hệ thống tưới nhỏ giọt của nước nào?", "hệ thống tưới nhỏ giọt của Israel", "name"),
 ("0148", "Làng Lộc bám quanh viền núi nào?", "viền núi Châm", "name"),
 ("0148", "Làng Lộc trước Đổi mới chịu những biến động gắn với công cuộc nào?", "công cuộc cải cách ruộng đất", "other"),
 ("0156", "Muốn biết nhà tồi tàn của nông dân thời phong kiến thì xem nhà chị Dậu trong tiểu thuyết nào?", "tiểu thuyết “Tắt đèn” của Ngô Tất Tố", "name"),
 ("0156", "Gia đình phu mỏ nào được miêu tả trong tiểu thuyết Vùng mỏ?", "gian nhà vợ chồng chị Le", "name"),
 ("0193", "Cái tên Quỳnh của cậu cả bị người ta gọi trại thành gì?", "biến báo đi thành Quềnh", "name"),
 ("0193", "Người ta bảo xương con gì làm bùa yêu rất nghiệm?", "bùa yêu rất nghiệm", "other"),
]
UNANSWERABLE = [
 "Vé vào làng cổ Hùng Lô giá bao nhiêu tiền?",
 "Trang trại ở Nghệ An có diện tích bao nhiêu héc-ta?",
 "Tuyến tàu điện Sky-line số 3 dài bao nhiêu ki-lô-mét?",
 "Nghệ sĩ Iulian Ochescu sẽ biểu diễn tại Việt Nam vào ngày nào?",
 "Một ký nhãn lồng Hưng Yên xuất khẩu sang Nhật có giá bao nhiêu?",
]

def norm(s):
    s = unicodedata.normalize("NFC", s).lower()
    return re.sub(r"[^\w\s]", " ", s).split()

def find_sub(hay, needle):
    for i in range(len(hay) - len(needle) + 1):
        if hay[i:i + len(needle)] == needle:
            return i
    return -1

def main(d, out):
    man = {e["source_id"]: e for e in json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))}
    rows = []
    cache = {}
    for n, (sc, query, fact, ftype) in enumerate(Q, 1):
        sid = f"VV34-{sc}"
        if sid not in cache:
            asr = json.load(open(glob.glob(os.path.join(d, f"{sid}_C0_*.json"))[0], encoding="utf-8"))
            ref = norm(man[sid]["reference_text"])
            hyp, owner = [], []          # hyp syllables and the segment each came from
            for k, s in enumerate(asr["segments"]):
                for t in norm(s["text"]):
                    hyp.append(t); owner.append(k)
            sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
            r2h = {}
            for a, b, size in sm.get_matching_blocks():
                for j in range(size):
                    r2h[a + j] = b + j
            cache[sid] = (asr, ref, hyp, owner, r2h)
        asr, ref, hyp, owner, r2h = cache[sid]
        f = norm(fact)
        i = find_sub(ref, f)
        assert i >= 0, (sid, fact)
        hits = [r2h[x] for x in range(i, i + len(f)) if x in r2h]
        ratio = round(len(hits) / len(f), 2)
        if hits:
            segs = sorted({owner[h] for h in hits})
        else:                             # nothing aligned: fall back to proportional position
            p = int(i / len(ref) * len(hyp)); segs = [owner[min(p, len(hyp) - 1)]]
        s0, s1 = asr["segments"][segs[0]], asr["segments"][segs[-1]]
        rows.append({"query_id": f"q{n:03d}", "query": query, "answerable": True, "fact_type": ftype,
                     "fact_text": fact, "script_id": sid, "topic": man[sid]["topic"],
                     "gold": {"source_id": sid, "start_seconds": s0["start_seconds"], "end_seconds": s1["end_seconds"]},
                     "gold_status": "provisional_from_C0_ASR_alignment", "match_ratio": ratio, "reviewer": None})
    for k, query in enumerate(UNANSWERABLE, 1):
        rows.append({"query_id": f"u{k:03d}", "query": query, "answerable": False, "fact_type": None,
                     "fact_text": None, "script_id": None, "topic": None, "gold": None,
                     "gold_status": "checked_absent_from_all_reference_texts", "match_ratio": None, "reviewer": None})
    with open(out, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(rows), "rows written to", out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
