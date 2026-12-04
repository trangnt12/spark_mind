# THÔNG TIN VỀ VIỆC THU THẬP VÀ SỬ DỤNG DỮ LIỆU CÁ NHÂN

### 1. Mục đích thu thập và sử dụng dữ liệu

SparkMind là dự án nghiên cứu khoa học được thực hiện trong khuôn khổ đề án thạc sĩ tại Trường Đại học Công nghiệp Hà Nội. Dữ liệu của người tham gia được thu thập và sử dụng nhằm nghiên cứu mối liên hệ giữa hành vi sử dụng mô hình ngôn ngữ lớn và tư duy sáng tạo của học sinh, sinh viên; đồng thời phục vụ việc đánh giá và phân tích câu trả lời trong quá trình nghiên cứu. Kết quả nghiên cứu được sử dụng trong đề án thạc sĩ và các công trình, tài liệu khoa học có liên quan, không phục vụ mục đích quảng cáo hoặc kinh doanh.

Việc tham gia nghiên cứu là hoàn toàn tự nguyện. Người tham gia có quyền từ chối tham gia hoặc rút lại sự đồng ý theo quy định của pháp luật.

### 2. Loại dữ liệu được thu thập

Trong quá trình tham gia SparkMind, hệ thống có thể thu thập và xử lý các loại dữ liệu sau: câu trả lời khảo sát, kết quả thực hiện trò chơi, bài làm (gõ trên máy) trong các trò chơi và các thông tin do người tham gia cung cấp thông qua biểu mẫu, bao gồm địa chỉ email, giới tính, lớp học và trường học (tùy thuộc vào nội dung biểu mẫu thực tế).

Hệ thống cũng ghi lại số lần sửa bài, loại trình duyệt và thiết bị đang dùng, thời gian làm bài (gồm thời gian làm từng câu, số lần rời khỏi trang và số lần dán nội dung) và tự tính một số dấu hiệu chất lượng bài làm (ví dụ làm quá nhanh hoặc chọn một đáp án cho mọi câu). Những thông tin này chỉ dùng để đánh giá chất lượng dữ liệu chung của nghiên cứu, không dùng để đánh giá hay công bố riêng về cá nhân.

Hệ thống lưu dấu vân tay mã hóa của địa chỉ mạng (địa chỉ IP đã băm, không lưu địa chỉ gốc). Dấu vân tay này được lưu để nhóm nghiên cứu kiểm tra thủ công khi nghi ngờ có gửi bài tự động hoặc spam, không dùng để loại người tham gia và không dùng để xác định danh tính. Việc giới hạn tốc độ gửi yêu cầu dùng địa chỉ IP tạm thời trong bộ nhớ của máy chủ, không lưu lại.

Dữ liệu nghiên cứu được gắn với một mã định danh riêng nhằm phục vụ việc quản lý, đối chiếu và phân tích. Hệ thống không yêu cầu người tham gia cung cấp số điện thoại hoặc thông tin tài khoản ngân hàng. Để hạn chế việc tiết lộ thông tin cá nhân, người tham gia được khuyến nghị không ghi họ tên, địa chỉ email, số điện thoại hoặc địa chỉ nơi ở trong nội dung bài làm.

### 3. Phạm vi tiếp cận và chia sẻ dữ liệu

Dữ liệu nghiên cứu chỉ được cung cấp trong phạm vi cần thiết cho các cá nhân, đơn vị trực tiếp tham gia thực hiện và đánh giá đề tài. Cụ thể, học viên thực hiện đề tài và giảng viên hướng dẫn được tiếp cận dữ liệu nghiên cứu để phục vụ hoạt động nghiên cứu, quản lý và kiểm tra kết quả. Hai người chấm được tiếp cận các bài làm đã gắn mã nghiên cứu nhằm thực hiện việc đánh giá và chấm điểm.

Bên cạnh đó, bài làm có thể được gửi đến dịch vụ trí tuệ nhân tạo Claude do Anthropic cung cấp để hỗ trợ đánh giá và phân tích câu trả lời. Trước khi gửi, hệ thống thực hiện che địa chỉ email và số điện thoại nếu phát hiện các thông tin này trong nội dung bài làm. Tuy nhiên, họ tên hoặc các thông tin nhận dạng khác do người tham gia tự ghi trong bài làm có thể không được hệ thống phát hiện và che tự động. Theo thiết kế hiện tại, yêu cầu gửi đến Claude không bao gồm địa chỉ email hoặc địa chỉ IP của người tham gia.

Việc sử dụng dịch vụ Claude và các nền tảng điện toán đám mây có thể dẫn đến việc dữ liệu được xử lý hoặc lưu trữ trên máy chủ đặt ngoài lãnh thổ Việt Nam. Các hạ tầng dự kiến sử dụng bao gồm MongoDB Atlas và nhà cung cấp dịch vụ máy chủ web. Phạm vi và địa điểm lưu trữ dữ liệu phụ thuộc vào cấu hình thực tế của từng nhà cung cấp dịch vụ.

Ngoài các trường hợp đã nêu, dữ liệu cá nhân không được chia sẻ cho tổ chức hoặc cá nhân khác, trừ trường hợp có yêu cầu của cơ quan nhà nước có thẩm quyền theo quy định pháp luật.

Khi công bố kết quả nghiên cứu, nhóm nghiên cứu sử dụng số liệu tổng hợp và có thể công bố hoặc chia sẻ bộ dữ liệu đã được ẩn danh hóa nhằm phục vụ cộng đồng nghiên cứu khoa học. Bộ dữ liệu này không chứa địa chỉ email hoặc nội dung bài làm. Các thông tin có khả năng xác định danh tính của người tham gia sẽ được loại bỏ hoặc khái quát hóa trước khi công bố hoặc chia sẻ.

### 4. Thời gian lưu trữ dữ liệu

Kết quả nghiên cứu đã được tổng hợp được lưu trữ lâu dài nhằm phục vụ việc tham khảo và đối chiếu kết quả. Đối với dữ liệu gốc, nhóm nghiên cứu tiếp tục lưu trữ để phục vụ công tác kiểm tra, xác minh và đối chiếu kết quả nghiên cứu trong thời gian cần thiết.

Sau khi hoàn tất đề án và các công bố khoa học có liên quan, các thông tin nhận dạng trực tiếp của người tham gia, bao gồm địa chỉ email, sẽ được xóa hoặc ẩn danh hóa. Dữ liệu sau khi được ẩn danh hóa có thể được lưu trữ lâu dài và sử dụng để công bố, chia sẻ cho mục đích nghiên cứu khoa học như đã nêu tại Mục 3.

Người tham gia có thể yêu cầu xóa dữ liệu theo quy định tại Mục 5. Tuy nhiên, sau khi dữ liệu đã được ẩn danh hóa và công bố hoặc chia sẻ, việc xác định, thu hồi hoặc xóa riêng dữ liệu của một cá nhân có thể không còn khả thi.

### 5. Quyền của người tham gia

Người tham gia có quyền được thông báo về việc thu thập và sử dụng dữ liệu cá nhân; quyền đồng ý hoặc không đồng ý với việc xử lý dữ liệu; quyền yêu cầu xem, chỉnh sửa, xóa hoặc hạn chế xử lý dữ liệu; và quyền rút lại sự đồng ý theo quy định pháp luật. Các yêu cầu liên quan đến việc thực hiện quyền của người tham gia sẽ được nhóm nghiên cứu tiếp nhận và xử lý theo quy định hiện hành.

Để thực hiện các quyền nêu trên hoặc gửi yêu cầu, thắc mắc liên quan đến dữ liệu cá nhân, người tham gia có thể liên hệ nhóm nghiên cứu qua địa chỉ email: nguyenthitrang.ttd@gmail.com. Khi gửi yêu cầu, người tham gia vui lòng cung cấp mã nghiên cứu (mã tham gia được phát) để nhóm nghiên cứu xác định dữ liệu có liên quan; có thể ghi thêm địa chỉ email đã dùng để tham gia, nếu có.

### 6. Biện pháp bảo vệ dữ liệu

Nhóm nghiên cứu áp dụng các biện pháp quản lý và kỹ thuật phù hợp nhằm bảo vệ dữ liệu cá nhân, hạn chế nguy cơ truy cập, sử dụng, thay đổi hoặc tiết lộ dữ liệu trái phép. Dữ liệu được quản lý thông qua mã nghiên cứu; quyền truy cập được giới hạn đối với những cá nhân có trách nhiệm trực tiếp trong quá trình thực hiện đề tài.

Theo thiết kế hệ thống, địa chỉ IP không được lưu trữ dưới dạng gốc. Việc lưu trữ và xử lý dữ liệu trên các nền tảng điện toán đám mây được thực hiện theo cấu hình và chính sách bảo mật tương ứng của từng nhà cung cấp dịch vụ.

### 7. Thông tin đơn vị thực hiện và liên hệ

Đơn vị thực hiện nghiên cứu: Trường Đại học Công nghiệp Hà Nội (HaUI). Người phụ trách đề tài: Nguyễn Thị Trang.

Mọi thắc mắc, yêu cầu hoặc phản ánh liên quan đến việc thu thập, sử dụng và bảo vệ dữ liệu cá nhân trong khuôn khổ dự án SparkMind, vui lòng liên hệ nhóm nghiên cứu qua địa chỉ email: nguyenthitrang.ttd@gmail.com.

### 8. Căn cứ pháp lý

Việc thu thập, sử dụng, lưu trữ và chia sẻ dữ liệu cá nhân trong khuôn khổ dự án SparkMind được thực hiện trên cơ sở tuân thủ các quy định pháp luật Việt Nam về bảo vệ dữ liệu cá nhân, đặc biệt là **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15**, có hiệu lực từ ngày 01/01/2026, và **Nghị định số 356/2025/NĐ-CP** quy định chi tiết một số điều và biện pháp thi hành Luật này.

Văn bản pháp luật tham khảo:

- [Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/91qh.signed.pdf).
- [Tra cứu Nghị định số 356/2025/NĐ-CP trên Cổng văn bản Chính phủ](https://vanban.chinhphu.vn/). 