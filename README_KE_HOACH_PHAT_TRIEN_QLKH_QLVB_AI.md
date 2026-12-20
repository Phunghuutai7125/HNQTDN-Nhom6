# Kế hoạch phát triển QLKH, QLVB và AI

Tài liệu này đặt ở thư mục `ttdn`, bên ngoài repo `Business-Internship`, để nhóm dễ mở và cùng thống nhất hướng làm. Việc triển khai bắt đầu bằng kiểm tra baseline và xử lý các rủi ro dữ liệu trước khi gọi AI thật.

## 1. Hiện trạng

- Nền tảng là Odoo 20 trong [Business-Internship](./Business-Internship); tiếp tục phát triển addon ở đây, không sửa Odoo core và không làm trên repo Odoo 15 `NHOM6-PHT`.
- Các module `quan_ly_khach_hang`, `quan_ly_van_ban`, `dnu_ai_base` và `nhan_su_ai` được ghi nhận là đã cài trong database `ttdn_odoo20`; cần xác minh lại trạng thái database trước khi chạy thử.
- Đã có bản AI đầu tiên:
  - **QLKH:** hỏi dữ liệu khách hàng bằng tiếng Việt, tóm tắt tương tác, phân tích cảm xúc/ưu tiên và gợi ý phản hồi.
  - **QLVB:** đọc PDF/ảnh, trích xuất thông tin và đề xuất loại văn bản, lĩnh vực, độ khẩn, đơn vị xử lý.
  - Trang hỏi AI QLKH hiện giới hạn truy vấn ở khách hàng, hợp đồng, cơ hội và phản hồi; Gemini chỉ tạo bộ lọc, dữ liệu được đọc cục bộ theo quyền ORM.
  - AI QLVB chỉ nhận văn bản đến có độ mật Công khai; các mức khác bị chặn phía máy chủ.
- **Chưa cấu hình Gemini API key**, nên chưa kiểm chứng chất lượng AI qua API thật. Các luồng AI hiện tại mới được kiểm thử bằng phản hồi giả lập.
- Đã nạp dữ liệu demo vào database `ttdn_odoo20`: 15 khách hàng, 15 hợp đồng, 15 cơ hội, 15 tương tác, 15 phản hồi và 15 văn bản đến; hai văn bản đến bổ sung được tạo tự động từ luồng phản hồi 1-2 sao.
- Chưa nạp demo văn bản đi: các XML demo hiện tham chiếu `nhan_su.demo_nhan_vien_*`, nhưng module `nhan_su` không khai báo các external ID này.
- Odoo đang dừng. Không nhập dữ liệu thật hoặc văn bản mật trong lúc thử nghiệm.

## 2. Nguyên tắc phát triển

1. Hoàn thiện nghiệp vụ thường trước; AI hỗ trợ thao tác, không thay thế quy trình và người phê duyệt.
2. AI chỉ **đề xuất**. Không tự ký hợp đồng, gửi phản hồi, đổi trạng thái, phân công hoặc chuyển văn bản.
3. Luôn kiểm tra kết quả có cấu trúc trước khi dùng. Domain hỏi khách hàng chỉ được phép truy vấn các trường đã cho phép và phải chạy qua quyền ORM của người dùng.
4. Chỉ gửi dữ liệu lên Gemini sau khi người dùng chủ động bấm nút và thấy cảnh báo. Không gửi hồ sơ mật, bí mật kinh doanh hoặc dữ liệu cá nhân không được phép chia sẻ.
5. Không ghi API key vào source, README công khai, log, ảnh chụp màn hình hay Git. Chỉ cấu hình qua biến môi trường hoặc System Parameters.
6. Giữ database Odoo 15 cũ để đối chiếu; chưa đặt phạm vi chuyển dữ liệu/migrate database vào kế hoạch này.

## 3. Các giai đoạn đề xuất

### Giai đoạn A - Chuẩn bị môi trường và dữ liệu thử

- Chốt database riêng cho nhóm và cách mỗi thành viên chạy Odoo.
- Cấu hình Gemini API key an toàn cho máy chạy thử; thống nhất model, quota/chi phí và ai được phép sử dụng.
- Tạo bộ dữ liệu giả, có đủ khách hàng cá nhân/doanh nghiệp, cơ hội, hợp đồng, tương tác, phản hồi, văn bản đến/đi và tệp scan mẫu.
- Viết kịch bản thao tác và kết quả mong đợi trước khi đánh giá AI.

**Điều kiện hoàn thành:** từng thành viên chạy được app; dữ liệu mẫu có thể tạo lại; khóa không nằm trong source; nhóm biết loại dữ liệu nào không được đưa lên Gemini.

### Giai đoạn B - Củng cố nghiệp vụ QLKH

- Rà soát tính duy nhất và tính hợp lệ của email, số điện thoại, mã khách hàng và mã hợp đồng.
- Chốt vòng đời cơ hội: giai đoạn, người phụ trách, lịch chăm sóc và việc cần làm tiếp theo.
- Kiểm tra hợp đồng: ngày bắt đầu/kết thúc, trạng thái, xác nhận, nhiệm vụ triển khai, nhắc sắp hết hạn.
- Chuẩn hóa lịch sử tương tác và phản hồi; kiểm tra việc phản hồi 1-2 sao tạo đúng một nhiệm vụ khẩn, không tạo trùng.
- Bổ sung báo cáo cơ bản: khách hàng theo trạng thái/loại, cơ hội theo giai đoạn, hợp đồng sắp hết hạn, phản hồi cần xử lý.

**Điều kiện hoàn thành:** người dùng có thể theo một khách hàng từ cơ hội → hợp đồng → tương tác/phản hồi → nhiệm vụ; dữ liệu không bị tạo trùng trong các luồng chính.

### Giai đoạn C - Đưa AI QLKH từ bản thử thành tính năng dùng được

- **Tóm tắt tương tác:** nêu nhu cầu, vấn đề còn mở và bước chăm sóc tiếp theo; ghi rõ chỉ dựa trên nội dung đã có.
- **Phân tích phản hồi:** phân loại cảm xúc/độ ưu tiên, tóm tắt và soạn gợi ý trả lời. Nhân viên đọc, sửa và tự gửi; AI không gửi thay.
- **Hỏi dữ liệu bằng tiếng Việt:** mở rộng bộ câu hỏi cho khách hàng, hợp đồng, cơ hội và phản hồi theo danh sách trường cho phép. Không gửi danh sách kết quả khách hàng lên Gemini; Odoo tự truy vấn và áp dụng quyền hiện hành.
- Thử câu hỏi rõ ràng, mơ hồ, không liên quan, yêu cầu lọc rộng và prompt injection; nếu AI tạo bộ lọc sai/không an toàn thì từ chối, không tự chuyển thành truy vấn khác.
- Đánh giá câu trả lời trên bộ câu hỏi chuẩn; ghi nhận trường hợp sai và chỉnh prompt/validator trước khi mở rộng.

**Điều kiện hoàn thành:** truy vấn chỉ đọc dữ liệu được cấp quyền; câu trả lời không tự bịa dữ liệu; phân tích AI không làm thay đổi trạng thái nghiệp vụ; lỗi thiếu key/quota/API hiển thị rõ.

### Giai đoạn D - Củng cố nghiệp vụ và AI QLVB

- Hoàn thiện quy trình văn bản đến/đi: số văn bản, loại/lĩnh vực, cơ quan, độ mật/khẩn, hạn xử lý, người/đơn vị phụ trách và lịch sử chuyển trạng thái.
- Kiểm tra quyền xem, sửa, tải tệp và các quy tắc với văn bản mật; phân biệt văn bản nội bộ với tài liệu được phép dùng AI bên ngoài.
- Với tệp được phép chia sẻ, AI đề xuất số/ký hiệu, ngày ban hành, trích yếu, loại, lĩnh vực, độ khẩn và đơn vị xử lý.
- Trong khi chưa có chính sách chia sẻ dữ liệu được phê duyệt, chỉ cho phép gửi văn bản có độ mật **Công khai** tới Gemini; các mức khác phải bị chặn ở phía máy chủ, không chỉ dựa vào cảnh báo trên giao diện.
- Hiển thị rõ từng giá trị AI trích được; người dùng xác nhận từng gợi ý trước khi ghi vào văn bản. Không tự chuyển văn bản cho đơn vị AI chọn.
- Thử PDF có thể tìm kiếm, PDF scan, ảnh xoay/mờ, thiếu trường, sai ngày, sai loại và tệp không hỗ trợ. AI phải để trống hoặc báo cần kiểm tra thay vì tự đoán.
- Sau OCR/trích xuất, mới cân nhắc tính năng bổ sung: tóm tắt dài, phát hiện hạn trả lời, tìm văn bản liên quan và soạn dự thảo phản hồi.

**Điều kiện hoàn thành:** kết quả trích xuất được kiểm tra kiểu dữ liệu/danh mục; tệp quá lớn hoặc sai định dạng bị chặn; người dùng luôn duyệt trước khi áp dụng; không thử với văn bản mật trên Gemini.

### Giai đoạn E - Liên thông QLKH và QLVB

- Đảm bảo văn bản sinh từ hợp đồng/phản hồi có liên kết ngược tới bản ghi nguồn.
- Tránh tạo lặp văn bản/nhiệm vụ khi người dùng bấm lại hoặc chạy lại xử lý.
- Thống nhất loại văn bản, sổ văn bản, số thứ tự và người chịu trách nhiệm.
- Tách rõ văn bản sinh tự động theo quy tắc nghiệp vụ với nội dung AI chỉ mang tính gợi ý.

**Điều kiện hoàn thành:** có thể lần theo khách hàng → hợp đồng/phản hồi → nhiệm vụ/văn bản; chạy lặp không sinh bản ghi trùng.

### Giai đoạn F - Kiểm thử, trình bày và bàn giao

- Chạy test tự động cho quyền truy cập, luồng nghiệp vụ, lỗi API, đầu ra không hợp lệ, giới hạn tệp và thao tác lặp.
- Chạy thử thủ công trên database demo riêng; không dùng database có dữ liệu thật để kiểm thử Gemini.
- Chuẩn bị tài khoản theo vai trò, dữ liệu demo, kịch bản trình bày và hướng dẫn cài/cập nhật.
- Ghi nhận giới hạn đã biết, cách đổi API key, cách xử lý lỗi và quy trình sao lưu database.

**Điều kiện hoàn thành:** cài mới và cập nhật module được; kịch bản demo chạy đầu-cuối; nhóm biết cách tắt AI khi thiếu key/quota hoặc không được phép gửi dữ liệu.

## 4. Tiến độ triển khai hiện tại

- Trang hỏi AI QLKH hỗ trợ truy vấn khách hàng, hợp đồng, cơ hội và phản hồi; domain, model và trường kết quả đều bị giới hạn bằng allowlist, kết quả truy vấn tối đa 30 bản ghi và được Odoo đọc theo quyền người dùng.
- AI QLVB chỉ gửi văn bản đến có độ mật Công khai; có chặn phía máy chủ và cảnh báo trên giao diện.
- Phân tích phản hồi giới hạn nội dung 8.000 ký tự; tóm tắt tương tác gửi tối đa 20 ghi chú, mỗi ghi chú không quá 2.000 ký tự.
- Database `ttdn_odoo20` đã có dữ liệu demo QLKH và văn bản đến để xem; văn bản đi chưa được nạp do thiếu external ID nhân sự trong dữ liệu demo.
- Đã thêm dữ liệu nhân viên demo và nạp đủ 15 văn bản đi trong database demo mới.
- Đã bổ sung cơ chế không tạo trùng nhiệm vụ/văn bản khi ký lại hợp đồng hoặc chạy lại quy trình phản hồi thấp.
- Đã chạy test hồi quy cho dịch vụ AI, QLKH và QLVB; chưa gọi Gemini thật vì chưa có key/chấp thuận chính sách dữ liệu.

## 5. Thứ tự ưu tiên

1. Xác minh trạng thái database và dữ liệu demo hiện có; chỉ bổ sung dữ liệu giả còn thiếu. Chuẩn bị key Gemini an toàn và xin phê duyệt chính sách dữ liệu trước khi gọi API thật.
2. Chạy thử và đánh giá ba luồng AI đã có: hỏi QLKH, phân tích phản hồi/tóm tắt tương tác, OCR văn bản.
3. Sửa các lỗi nghiệp vụ QLKH/QLVB được phát hiện; bổ sung báo cáo và luồng nhắc việc thiết yếu.
4. Hoàn thiện AI QLKH và QLVB theo tiêu chí đo được, người dùng duyệt trước khi áp dụng.
5. Hoàn thiện liên thông, kiểm thử quyền/bảo mật, chuẩn bị demo và bàn giao.

Có thể tiếp tục kiểm thử tự động bằng API giả lập khi chưa có key; không gọi Gemini thật hoặc gửi dữ liệu thật trước khi hoàn tất phê duyệt chính sách dữ liệu. Checkout mục tiêu đang dùng Odoo 20.0 bản FINAL; không sửa Odoo core và giữ thay đổi ở mức sửa lỗi cần thiết trên bản ổn định.

Không nên bắt đầu bằng chatbot tự do có quyền sửa dữ liệu hoặc tự động xử lý văn bản. Hãy ổn định nghiệp vụ và giới hạn AI vào các tác vụ đọc, tóm tắt, phân loại, gợi ý trước.

## 6. Cấu hình và lưu ý dữ liệu AI

- Provider đã chọn: **Google Gemini**.
- Cấu hình bằng `GEMINI_API_KEY` hoặc System Parameter `dnu_ai_base.gemini_api_key`; model dùng `dnu_ai_base.gemini_model`.
- Nội dung phản hồi, một phần lịch sử tương tác và tệp được chọn trong QLVB được gửi tới Gemini khi người dùng chạy tính năng tương ứng.
- Câu hỏi QLKH được gửi tới Gemini để tạo bộ lọc; dữ liệu khách hàng được Odoo truy vấn cục bộ theo quyền người dùng, không gửi kết quả truy vấn trở lại Gemini.
- Trước khi dùng với dữ liệu thật, nhóm cần thống nhất chính sách của trường/đơn vị về dữ liệu cá nhân, lưu trữ và xử lý bởi dịch vụ AI bên ngoài.
- Nếu bắt buộc xử lý văn bản mật hoặc dữ liệu không được phép rời máy chủ, cần nghiên cứu lựa chọn AI nội bộ như một nhánh riêng; không chuyển sang Ollama/local trong phạm vi hiện tại nếu chưa chốt hạ tầng và chất lượng.
