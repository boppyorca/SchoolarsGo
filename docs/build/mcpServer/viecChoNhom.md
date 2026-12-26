# Việc cần nhóm làm

Phát hiện khi làm MCP server (25/12/2026), nằm ngoài `chatbot/` và `ai/` nên chưa sửa. Số liệu theo bản v2 trong `chatbot/eval/v2Facts.json` và ảnh chụp cùng ngày.

| Việc | Vì sao |
|---|---|
| Thêm học bổng MEXT (chính phủ Nhật) | Hỏi "MEXT" hay "học bổng chính phủ Nhật" đều không có bản nào. Đây là học bổng được hỏi nhiều với người muốn đi Nhật |
| Điền tóm tắt và ngành (`summary`, `field_of_study`) cho bản v2 | Trong 284 học bổng còn mở đã chụp, 31 bản có tóm tắt, không bản nào có ngành. Xếp hạng theo ngành gần như chỉ dựa vào tiêu đề. Điền xong thì chụp lại học bổng và đo lại xếp hạng (`ai/README.md`, mục "Bảng đo xếp hạng") |
| Đồng bộ `degree_source`, `eligible_nationalities`, `max_age` xuống bản chép local | Thiếu ba cột này nên quốc tịch và tuổi luôn là "chưa rõ", còn bậc học phải coi là đáng tin dù không biết nguồn |
| Bổ sung bậc học cho 87 bản đang để trống | Lọc theo bậc vẫn phải giữ các bản này và ghi "chưa rõ", người dùng phải tự mở trang nguồn |
| Sửa cột `provider` của các bản đang chứa một mẩu câu | Ví dụ "al Psychology (53580)": đó là chữ cắt ra từ trang nguồn, không phải tên đơn vị cấp, nhưng thẻ học bổng vẫn hiện nó |
| Điền `min_gpa` khi phần chữ đã ghi điểm tối thiểu | Ví dụ bản của Đại học Tôn Đức Thắng: điểm nằm trong chữ mà cột để trống, nên xét điều kiện chỉ ra "chưa rõ" |
| Tách mốc hạn của Gates Cambridge thành hai mốc: 08/12/2026 ("khóa có hạn tháng 12") và 06/01/2027 ("khóa có hạn tháng 1") | Dữ liệu gộp thành một mốc 06/01/2027, phạm vi ghi "một số khóa đã đóng ngày 08/12/2026", nên thẻ chỉ báo "còn nhận hồ sơ". Tách ra thì thẻ tự có LƯU Ý "có 1 mốc hạn khác đã qua", như bản Cambridge International |
| Bản RTP Úc: thêm một mốc không ngày, ghi chú kiểu "mỗi trường Úc một hạn, xem trang của từng trường" | Hai mốc đang có (31/01 và 15/05/2027) chỉ là của khoa Y, Đại học Melbourne, nhưng thẻ hiện 31/01/2027 như hạn chung. Thêm mốc này thì thẻ tự có LƯU Ý |
| Thêm "(AIT)" vào tiêu đề "2027 Royal Thai Government Scholarships For International Students" | Đơn vị cấp là Asian Institute of Technology nhưng tên này chỉ nằm ở `provider`. Tìm theo tên chỉ so tiêu đề, nên hỏi "AIT" ra gợi ý ARES (trùng chữ cái đầu) còn "AIT Thái Lan" thì không thấy |
| Ghi ngày mở nhận đơn thành trường riêng của mốc hạn | 5 bản chưa mở đăng ký (Nitori từ 17/02/2027, IMARC, IMAgein, ARURCOHE, Sophia New Student) vẫn hiện "còn nhận hồ sơ", vì ngày mở chỉ nằm trong chữ phạm vi của mốc |
| Sau mỗi lần nạp dữ liệu: dò phạm vi mốc hạn có chữ "đại học" đứng cạnh bậc khác ("đại học và sau đại học", "ứng viên có bằng cử nhân") | MCP server đọc bậc học từ phạm vi để biết hạn của bậc được hỏi đã qua chưa; các cụm này có thể bị đọc sai và làm thẻ ẩn nhầm hạn còn hiệu lực. 305 mốc hiện có không dính |
| Tìm và điền mốc hạn cho các bản đang chưa rõ hạn khi trang nguồn đã công bố; làm trước Nhật và Anh | (26/12, đếm qua MCP server) 106 trong 301 bản công cụ tìm kiếm trả ra đang chưa rõ hạn. Hỏi kèm khoảng hạn thì chúng không hiện ra, chỉ được đếm trong ghi chú; bỏ khoảng hạn cũng không thấy hết vì bản có hạn xếp trước. Thạc sĩ ở Nhật thấy 5/28 bản ghi đúng nước, ở Anh 0/13 |
| Kiểm lại bản Erasmus Mundus EMPHID (id `a6ba8560-3540-58dd-8b23-6183719b71b3`) | (26/12) Phần chữ ghi "Kỳ nhập học: 2025/2027" nhưng hạn là 31/12/2026 và thẻ báo còn nhận hồ sơ: một trong hai chỗ đã cũ. Chưa mở được trang nguồn (masterpublichealthdisasters.eu không phản hồi lúc kiểm) để biết chỗ nào sai |
