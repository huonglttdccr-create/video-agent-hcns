# Giải mã video mẫu – Quy chuẩn phong cách "Dark Motion"

Nguồn: video kiến thức thuế/kế toán dạng nói chuyện, 181 giây, 720×1280, 30 fps. Tọa độ tính theo % chiều rộng (W) và chiều cao (H) khung hình.

## 1. Cấu trúc dựng
| Thành phần | Đặc điểm |
|---|---|
| A-roll | 1 góc máy cố định, trung cảnh ngang ngực, người nói cầm micro cài áo, nền văn phòng sáng có tranh xe |
| Card nền tối | Xen kẽ khoảng 12–20 giây/lần, dài 3–8 giây, giọng nói chạy liên tục |
| Cắt cảnh | Không có cắt cứng (phát hiện cảnh ở ngưỡng 0,08 không thấy điểm nào); mọi chuyển cảnh đều là mờ + tối dần |
| Màu A-roll | Ấm nhẹ; nửa dưới tối dần sang đen từ khoảng 45% H; vignette nhẹ 2 bên |
| Nền card | Gradient tròn: tâm xám than (~#28282D) ở phía trên → viền gần đen (~#0B0B0C) |

## 2. Phụ đề động
| Thuộc tính | A-roll | Card |
|---|---|---|
| Vị trí | Căn trái x ≈ 10% W, dòng nhỏ ở y ≈ 55% H | Căn giữa, y ≈ 15–18% H |
| Dòng nhỏ (ngữ cảnh) | Trắng, đậm vừa, ≈ 2% H | Như A-roll |
| Dòng to (từ khóa) | Trắng, rất đậm, ≈ 4–4,5% H | ≈ 4,5–5% H |
| Hiệu ứng | Từng từ hiện: mờ → nét, trượt lên nhẹ, ~0,2 giây | Như A-roll |
| Biến thể nhấn | Hộp đỏ chữ trắng ("Đừng bỏ qua", "2026 và 2027.", "1 tỷ đồng") · chữ đỏ nghiêng ("mất đi quyền", "số thuần", "thật kỹ") | |
| Khi có bảng kính trên A-roll | Phụ đề dời xuống y ≈ 70% H | |

## 3. Đồ họa
| Loại | Mô tả | Vị trí |
|---|---|---|
| Chữ khổng lồ sau người | "30%" đỏ rất đậm, mờ dần phía dưới, nằm sau đầu người nói | Trên đầu, y ≈ 10–30% H |
| Lower-third | Hộp trắng chữ đen đậm (tên) + dòng chức danh nhỏ màu trắng | x ≈ 10% W, y ≈ 73% H |
| Thẻ văn bản (doc chip) | Kính mờ bo tròn, ô đỏ có icon tài liệu, tên văn bản đậm + dòng phụ nhỏ | Giữa, y ≈ 17% H |
| Bảng công tắc | Kính mờ, mỗi dòng: nhãn + công tắc xanh (có) / đỏ (không), hiện lần lượt | Giữa, y ≈ 55% H |
| Chữ "shout" | Chữ in hoa đỏ đậm, nghiêng ~5°, đổ bóng ("CỘNG SAI", "NHẢY BẬC") | Trên đầu, y ≈ 15% H |
| Card số liệu | Gạch đỏ + nhãn in hoa giãn chữ màu xám; số trắng khổng lồ + đơn vị đỏ; gạch chân đỏ chạy ra + gạch xám mảnh | Căn trái, y ≈ 40–55% H |
| Card luồng | Vòng tròn viền đỏ chứa icon đỏ, nối bằng mũi tên đỏ, nhãn trắng đậm bên dưới | y ≈ 47% H |
| Card biểu đồ | Cột gradient đỏ → cam vàng, nhãn giá trị dạng viên thuốc đỏ, cột mọc dần | Đáy y ≈ 60% H |
| Card danh sách | Thẻ tối bo góc, chấm đỏ đánh số 01/02, tiêu đề đậm, dòng phụ xám | Từ y ≈ 29% H |
| Card icon | Ô vuông bo góc đỏ sẫm, icon đỏ, nhãn xám | Giữa |
| Tóm lại | Kính mờ, tiêu đề "TÓM LẠI" đỏ, các dòng có dấu tick đỏ hiện lần lượt | y ≈ 53% H |

## 4. Âm thanh (đo bằng ffmpeg)
| Thuộc tính | Giá trị |
|---|---|
| Độ to tích hợp | -14,0 LUFS |
| Dải động (LRA) | 3,1 LU (giọng được nén mạnh, đều) |
| Nhạc nền | Rất nhỏ, stereo, thấp hơn giọng khoảng 35 dB, có điểm nhấn đều ~3,7 giây |
| SFX | Điểm âm thanh stereo xuất hiện gần các lúc chuyển cảnh và đồ họa hiện (suy ra từ phân tích; không nghe trực tiếp được) |

## 5. Khác biệt có chủ đích so với mẫu
| Mẫu | Skill |
|---|---|
| Font dạng SF Pro / Inter | Be Vietnam Pro (giấy phép mở, dấu tiếng Việt đẹp) |
| Nhạc nền có bản quyền | Không kèm nhạc; người dùng tự thêm nhạc được phép dùng |
| Tên/logo kênh gốc | Thay bằng tên người dùng |
