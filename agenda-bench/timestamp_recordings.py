"""Invented recordings for timestamp_bench.py. Each sentence is spoken by a synthetic voice, so its start is known exactly.

lead: silence before the first sentence (s). gap: silence after each sentence (s). pause_after: longer silence after
sentence i (s). noise: white noise level. rate: speaking rate given to the macOS `say` command.
questions: (question, index of the sentence with the answer).
TUNED was used to choose the split lengths. HELD_OUT was written after that code was fixed and before any scoring.
RANDOM was added after the Zipformer code was fixed and before scoring it: known sentences with random silences, noise and speed.
"""
import random

TUNED = {
    "hop-nhom": dict(lead=6.0, gap=0.8, noise=0, rate=175, sentences=[
        "Chào mọi người, hôm nay nhóm mình họp nhanh về tiến độ dự án.",
        "Phần giao diện đã xong, bạn Hương sẽ gửi bản thiết kế cuối cùng.",
        "Phần cơ sở dữ liệu thì anh Dũng phụ trách, hiện còn thiếu hai bảng.",
        "Về ngân sách, chúng ta còn mười hai triệu đồng cho tháng này.",
        "Tiền thuê máy chủ mỗi tháng là ba triệu đồng.",
        "Khách hàng muốn xem bản thử nghiệm vào sáng thứ sáu.",
        "Buổi thuyết trình sẽ diễn ra ở phòng họp tầng bảy.",
        "Bạn Lan sẽ chuẩn bị tài liệu in cho khách hàng.",
        "Nếu có lỗi nghiêm trọng thì gọi ngay cho anh Dũng.",
        "Cảm ơn mọi người, cuộc họp kết thúc ở đây.",
    ], questions=[
        ("Ngân sách tháng này còn bao nhiêu?", 3),
        ("Tiền thuê máy chủ mỗi tháng bao nhiêu?", 4),
        ("Buổi thuyết trình diễn ra ở đâu?", 6),
        ("Ai chuẩn bị tài liệu in?", 7),
    ]),
    "tin-nhan-thoai": dict(lead=0.2, gap=0.12, noise=0, rate=205, sentences=[
        "Alo em ơi, chị vừa ra khỏi nhà rồi nhé.",
        "Chị để chìa khóa dưới chậu cây trước cửa.",
        "Trong tủ lạnh có nồi canh chua, em hâm lại rồi ăn.",
        "Nhớ cho con mèo ăn lúc sáu giờ chiều.",
        "Chiều nay có người đến sửa máy giặt, em mở cửa giúp chị.",
        "Tiền sửa máy giặt chị để trong ngăn kéo bàn làm việc.",
        "Mẹ gọi điện bảo cuối tuần này cả nhà về quê ăn giỗ.",
        "Em mua giúp chị hai ký cam sành ở chợ đầu ngõ.",
        "Tối nay chị về muộn, khoảng mười giờ mới tới nhà.",
        "Có gì gấp thì nhắn tin cho chị nhé.",
    ], questions=[
        ("Chìa khóa để ở đâu?", 1),
        ("Mấy giờ cho mèo ăn?", 3),
        ("Tiền sửa máy giặt để ở đâu?", 5),
        ("Tối nay chị về lúc mấy giờ?", 8),
    ]),
    "phong-van": dict(lead=1.0, gap=1.2, noise=0, rate=165, pause_after={4: 18.0}, sentences=[
        "Xin chào quý vị, hôm nay chúng ta trò chuyện với một người trồng cà phê ở Đắk Lắk.",
        "Gia đình tôi trồng cà phê từ năm một nghìn chín trăm tám mươi lăm.",
        "Vườn cà phê hiện nay rộng khoảng năm héc ta.",
        "Mùa thu hoạch thường bắt đầu vào tháng mười một.",
        "Chúng ta tạm nghỉ một chút rồi quay lại ngay.",
        "Khó khăn lớn nhất của gia đình tôi là thiếu nước tưới vào mùa khô.",
        "Năm ngoái giá cà phê tăng gấp đôi so với năm trước.",
        "Chúng tôi bán phần lớn cà phê cho một công ty ở Buôn Ma Thuột.",
        "Con gái tôi đang học ngành nông nghiệp để tiếp nối công việc.",
        "Xin cảm ơn bác đã chia sẻ với chương trình.",
    ], questions=[
        ("Vườn cà phê rộng bao nhiêu?", 2),
        ("Khó khăn lớn nhất khi trồng cà phê là gì?", 5),
        ("Cà phê được bán cho ai?", 7),
        ("Con gái bác nông dân học ngành gì?", 8),
    ]),
    "bai-giang": dict(lead=0.5, gap=0.05, noise=0, rate=190, sentences=[
        "Hôm nay lớp mình học về vòng tuần hoàn của nước.",
        "Nước ở biển và sông hồ bốc hơi nhờ nhiệt của mặt trời.",
        "Hơi nước bay lên cao, gặp lạnh rồi ngưng tụ thành mây.",
        "Khi các giọt nước đủ nặng thì chúng rơi xuống thành mưa.",
        "Một phần nước mưa thấm xuống đất và trở thành nước ngầm.",
        "Phần còn lại chảy ra sông rồi đổ về biển.",
        "Khoảng chín mươi bảy phần trăm nước trên trái đất là nước mặn.",
        "Bài tập về nhà là vẽ sơ đồ vòng tuần hoàn của nước.",
        "Các em nộp bài tập vào thứ tư tuần sau.",
        "Bài kiểm tra giữa kỳ sẽ có mười câu hỏi trắc nghiệm.",
    ], questions=[
        ("Mây hình thành như thế nào?", 2),
        ("Bao nhiêu phần trăm nước trên trái đất là nước mặn?", 6),
        ("Khi nào nộp bài tập?", 8),
        ("Bài kiểm tra giữa kỳ có mấy câu hỏi?", 9),
    ]),
    "kho-hang": dict(lead=2.0, gap=0.6, noise=0.012, rate=180, sentences=[
        "Báo cáo kho hàng ngày hôm nay.",
        "Sáng nay kho nhận về hai mươi thùng sữa.",
        "Xe tải chở nước ngọt đến trễ một tiếng vì kẹt xe.",
        "Có ba thùng trứng bị vỡ, đã chụp ảnh gửi nhà cung cấp.",
        "Kệ số bốn bị lung lay, cần thợ sửa trong hôm nay.",
        "Hàng đông lạnh phải giữ ở nhiệt độ âm mười tám độ.",
        "Anh Tuấn giữ chìa khóa kho lạnh.",
        "Ngày mai sẽ kiểm kê toàn bộ khu vực bánh kẹo.",
        "Đơn hàng của siêu thị Hoa Mai cần giao trước chín giờ sáng.",
        "Hết báo cáo, cảm ơn anh chị.",
    ], questions=[
        ("Sáng nay kho nhận bao nhiêu thùng sữa?", 1),
        ("Kệ nào cần sửa?", 4),
        ("Ai giữ chìa khóa kho lạnh?", 6),
        ("Đơn của siêu thị Hoa Mai giao lúc nào?", 8),
    ]),
    "du-lich": dict(lead=12.0, gap=0.4, noise=0.004, rate=185, sentences=[
        "Mình tóm tắt lịch trình đi Đà Lạt cho cả nhóm nghe nhé.",
        "Xe khởi hành lúc năm giờ sáng ở công viên Lê Văn Tám.",
        "Khách sạn nằm trên đường Trần Phú, gần nhà thờ con gà.",
        "Ngày đầu tiên cả nhóm đi hồ Tuyền Lâm và chèo thuyền.",
        "Ngày thứ hai thì đi đồi chè Cầu Đất để ngắm bình minh.",
        "Buổi tối ngày thứ hai ăn lẩu gà lá é.",
        "Mỗi người đóng trước một triệu rưỡi cho bạn Khoa.",
        "Nhớ mang áo khoác vì ban đêm chỉ khoảng mười hai độ.",
        "Ngày cuối cùng mua dâu tây ở chợ đêm làm quà.",
        "Ai không đi được thì báo trước thứ năm.",
    ], questions=[
        ("Xe khởi hành ở đâu?", 1),
        ("Khách sạn nằm trên đường nào?", 2),
        ("Đóng tiền cho ai?", 6),
        ("Vì sao phải mang áo khoác?", 7),
    ]),
}
HELD_OUT = {
    "hoi-tro": dict(lead=8.0, gap=0.5, noise=0, rate=195, sentences=[
        "Cô chủ nhà nhắn mọi người trong khu trọ mấy việc sau đây.",
        "Tiền điện tháng này tính bốn nghìn đồng một số.",
        "Tiền nước mỗi phòng đóng một trăm nghìn.",
        "Cổng chính sẽ khóa lúc mười một giờ đêm.",
        "Xe máy để ở sân sau, đừng để trước cổng.",
        "Thứ bảy này thợ đến thông cống ở phòng số ba.",
        "Ai nuôi chó thì phải xích lại ban ngày.",
        "Mật khẩu mạng mới dán ở cửa phòng bếp chung.",
    ], questions=[
        ("Tiền nước mỗi phòng bao nhiêu?", 2),
        ("Cổng chính khóa lúc mấy giờ?", 3),
        ("Xe máy để ở đâu?", 4),
        ("Mật khẩu mạng mới dán ở đâu?", 7),
    ]),
    "noi-lien-tuc": dict(lead=0.3, gap=0.03, noise=0, rate=215, sentences=[
        "Hôm nay mình kể cho các bạn nghe về chuyến leo núi Bà Đen tuần trước.",
        "Tụi mình đi sáu người và bắt đầu leo từ bốn giờ sáng.",
        "Đường lên khá trơn vì đêm hôm trước có mưa lớn.",
        "Bạn Phúc bị trật chân ở lưng chừng núi nên phải quay lại.",
        "Lên tới đỉnh thì trời vừa sáng và mây phủ kín bên dưới.",
        "Tụi mình ăn bánh mì với chả lụa ngay trên đỉnh núi.",
        "Lúc xuống thì đi cáp treo hết hai trăm năm mươi nghìn một người.",
        "Tổng cộng cả chuyến đi mất khoảng chín tiếng đồng hồ.",
        "Lần sau tụi mình định đi núi Chứa Chan ở Đồng Nai.",
        "Bạn nào muốn đi chung thì đăng ký với chị Mai nhé.",
    ], questions=[
        ("Ai bị trật chân?", 3),
        ("Ăn gì trên đỉnh núi?", 5),
        ("Vé cáp treo bao nhiêu tiền?", 6),
        ("Lần sau định leo núi nào?", 8),
    ]),
    "nhieu-khoang-lang": dict(lead=3.0, gap=1.0, noise=0.002, rate=170, pause_after={1: 14.0, 4: 22.0}, sentences=[
        "Bác sĩ dặn lại cách uống thuốc cho bà ngoại.",
        "Thuốc huyết áp uống một viên vào buổi sáng.",
        "Thuốc dạ dày uống trước bữa ăn ba mươi phút.",
        "Không được uống chung thuốc với sữa hoặc nước bưởi.",
        "Nếu bị chóng mặt thì ngồi nghỉ và đo huyết áp lại.",
        "Lịch tái khám là ngày mười lăm tháng sau.",
        "Khi đi khám nhớ mang theo sổ bảo hiểm và kết quả xét nghiệm cũ.",
        "Phòng khám nằm ở lầu hai, bên cạnh nhà thuốc.",
    ], questions=[
        ("Thuốc dạ dày uống khi nào?", 2),
        ("Không được uống thuốc chung với gì?", 3),
        ("Lịch tái khám là ngày nào?", 5),
        ("Phòng khám nằm ở đâu?", 7),
    ]),
    "podcast-dai": dict(lead=4.0, gap=0.25, noise=0, rate=185, pause_after={11: 7.0}, sentences=[
        "Chào các bạn đã quay lại với chương trình kể chuyện nghề.",
        "Khách mời hôm nay là anh Sơn, thợ sửa đồng hồ ở phố cổ Hà Nội.",
        "Anh học nghề từ ông nội khi mới mười bốn tuổi.",
        "Chiếc đồng hồ đầu tiên anh sửa là của một thầy giáo già.",
        "Mỗi ngày anh nhận khoảng năm chiếc đồng hồ để sửa.",
        "Loại khó sửa nhất là đồng hồ quả quýt của Thụy Sĩ.",
        "Có chiếc anh phải mất ba tháng mới tìm được linh kiện.",
        "Vợ anh lo sổ sách và tiếp khách ở phía trước cửa hàng.",
        "Trong đợt dịch, cửa hàng phải đóng cửa gần nửa năm.",
        "Thời gian đó anh quay video dạy sửa đồng hồ trên mạng.",
        "Kênh của anh hiện có tám mươi nghìn người theo dõi.",
        "Sau đây là phần hỏi đáp với khán giả.",
        "Bạn Trang hỏi làm sao để đồng hồ không bị vào nước.",
        "Anh Sơn khuyên nên thay gioăng cao su mỗi hai năm một lần.",
        "Bạn Minh hỏi học nghề này mất bao lâu.",
        "Anh trả lời là cần ít nhất ba năm mới làm được việc.",
        "Anh sẽ mở lớp dạy miễn phí vào mùa hè năm sau.",
        "Lớp học chỉ nhận mười hai học viên.",
        "Địa chỉ cửa hàng là số chín phố Hàng Bồ.",
        "Cảm ơn các bạn đã lắng nghe và hẹn gặp lại.",
    ], questions=[
        ("Anh Sơn học nghề từ ai?", 2),
        ("Loại đồng hồ nào khó sửa nhất?", 5),
        ("Kênh của anh Sơn có bao nhiêu người theo dõi?", 10),
        ("Bao lâu nên thay gioăng cao su?", 13),
        ("Lớp học nhận bao nhiêu học viên?", 17),
        ("Địa chỉ cửa hàng ở đâu?", 18),
    ]),
    "ngoai-duong": dict(lead=1.5, gap=0.35, noise=0.03, rate=180, sentences=[
        "Em đang đứng ngoài đường nên hơi ồn, chị nghe rõ không?",
        "Em mới xem căn hộ ở quận Bình Thạnh xong.",
        "Căn này có hai phòng ngủ và một ban công nhỏ.",
        "Giá thuê là chín triệu một tháng, chưa tính phí quản lý.",
        "Chủ nhà yêu cầu đặt cọc hai tháng tiền nhà.",
        "Điểm trừ là không có chỗ đậu xe hơi.",
        "Trạm xe buýt cách nhà khoảng ba trăm mét.",
        "Chiều mai em xem thêm một căn ở Phú Nhuận.",
    ], questions=[
        ("Căn hộ có mấy phòng ngủ?", 2),
        ("Giá thuê một tháng bao nhiêu?", 3),
        ("Phải đặt cọc mấy tháng?", 4),
        ("Trạm xe buýt cách nhà bao xa?", 6),
    ]),
    "nau-an": dict(lead=0.0, gap=0.9, noise=0, rate=150, sentences=[
        "Hôm nay mẹ chỉ con nấu món thịt kho trứng.",
        "Thịt ba chỉ cắt miếng vuông, ướp với nước mắm và tỏi.",
        "Trứng vịt luộc chín rồi bóc vỏ để riêng.",
        "Thắng nước màu bằng hai muỗng đường, để lửa nhỏ.",
        "Đổ nước dừa tươi vào cho ngập mặt thịt.",
        "Kho khoảng một tiếng rưỡi thì thịt mềm.",
        "Cho trứng vào lúc còn ba mươi phút cuối.",
        "Ăn kèm với dưa giá và cơm trắng là ngon nhất.",
    ], questions=[
        ("Thịt ướp với gì?", 1),
        ("Thắng nước màu bằng gì?", 3),
        ("Kho thịt bao lâu thì mềm?", 5),
        ("Ăn kèm với gì ngon nhất?", 7),
    ]),
}

_rng = random.Random(20261230)
_sentences = [s for r in (*TUNED.values(), *HELD_OUT.values()) for s in r["sentences"]]
RANDOM = {
    f"ngau-nhien-{i}": dict(
        lead=round(_rng.uniform(0, 20), 1), gap=0, noise=_rng.choice([0, 0.002, 0.01, 0.03]), rate=_rng.randint(160, 215),
        pause_after={j: round(_rng.choice([_rng.uniform(0.05, 1), _rng.uniform(1, 15)]), 2) for j in range(8)},
        sentences=_rng.sample(_sentences, 8), questions=[])
    for i in range(6)
}
