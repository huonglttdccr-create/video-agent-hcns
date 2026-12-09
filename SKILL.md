---
name: video-dark-motion-hr
description: Dựng video dọc phong cách "Dark Motion" (A-roll + card nền tối, phụ đề chữ hiện mờ→nét, số liệu đỏ, SFX) cho kênh HR/Tài chính. Dùng khi cần edit video nói chuyện thành video kiến thức.
---

# Video Dark Motion HR

Phiên bản 1.0 · Chủ sở hữu: Trưởng phòng HCNS · Phong cách giải mã từ một video kiến thức thuế/kế toán dạng nói chuyện (181 giây, 720×1280).

Kích hoạt khi người dùng nói: "edit video giống mẫu", "dựng video dark motion", "làm phụ đề động", "thêm card số liệu", "edit video kiến thức", "render video", hoặc gửi video nói chuyện cần dựng.

## 0. Bộ công cụ trong skill
| File | Việc |
|---|---|
| `scripts/jumpcut.py` | Cắt khoảng lặng → nhịp nói liền mạch |
| `scripts/srt2spec.py` | Biến phụ đề .srt thành phần `captions` của spec.json, hiểu ký hiệu nhấn mạnh |
| `scripts/segment.py` | Tách người khỏi nền (mask) để đặt chữ khổng lồ phía sau người |
| `scripts/render.py` | Dựng toàn bộ: màu, chuyển cảnh mờ, phụ đề động, card, lớp phủ, âm thanh |
| `scripts/mix_audio.py` | Giọng -14 LUFS, nhạc nền tự hạ khi có giọng, SFX tự sinh (whoosh/pop/impact) |
| `assets/fonts/` | Be Vietnam Pro (giấy phép OFL, đọc tốt tiếng Việt) |
| `references/giai-ma-video-mau.md` | Quy chuẩn phong cách: màu, cỡ chữ, vị trí, thời gian, âm thanh |
| `references/spec-format.md` | Cấu trúc spec.json và mọi loại thành phần |
| `references/example-spec.json` | Spec mẫu đủ mọi hiệu ứng (chủ đề BHXH part-time) |

Cài đặt (máy người dùng hoặc môi trường của Claude): `pip install pillow numpy` và ffmpeg. `segment.py` cần thêm `pip install mediapipe opencv-python`.

## 1. Quy trình dựng (Claude làm theo đúng thứ tự)
| Bước | Việc | Lệnh / cách làm |
|---|---|---|
| 1 | Nhận video A-roll (quay dọc, người nói giữa khung, nền sáng gọn) và kịch bản/nội dung | Hỏi tên + chức danh cho lower-third nếu chưa có |
| 2 | Cắt khoảng lặng | `python3 jumpcut.py raw.mp4 -o aroll.mp4` |
| 3 | Có phụ đề theo thời gian của **aroll.mp4** | Người dùng xuất SRT từ CapCut (tự tạo phụ đề) hoặc Whisper. Nếu môi trường có công cụ chuyển giọng nói thì Claude tự làm |
| 4 | Đánh dấu nhấn mạnh trong SRT | `*từ khóa*` chữ to · `[từ khóa]` hộp đỏ · `_từ khóa_` đỏ nghiêng (xem quy tắc mục 2) |
| 5 | Tạo spec | `python3 srt2spec.py phude.srt -o spec.json --aroll aroll.mp4` |
| 6 | Claude bổ sung `cards` và `overlays` vào spec dựa trên nội dung lời nói (quy tắc mục 2) | Sửa trực tiếp spec.json |
| 7 | (Tùy chọn) mask cho chữ sau người | `python3 segment.py aroll.mp4 -o mask.mp4`, thêm `"mask": "mask.mp4"` |
| 8 | Dựng thử 15 giây đầu, xem khung hình, chỉnh | `python3 render.py spec.json -o preview.mp4 --preview 0-15` |
| 9 | Dựng bản đầy đủ | `python3 render.py spec.json -o final.mp4` |
| 10 | Kiểm tra: cắt 8–12 khung hình rải đều, xem chữ có tràn, đè mặt, sai chính tả không; đo âm lượng ≈ -14 LUFS | ffmpeg + xem ảnh |

Thời gian dựng tham khảo: khoảng 1,5 lần độ dài video ở 1080×1920.

## 2. Quy tắc biên tập (để giống video mẫu)
**Nhịp tổng thể**
- Cứ 12–20 giây chuyển sang 1 **card nền tối** dài 3–8 giây; giọng nói chạy liên tục bên dưới.
- Chuyển cảnh A-roll ↔ card: luôn là mờ dần + tối dần (0,35 giây), có whoosh. Không dùng cắt cứng hay hiệu ứng lòe loẹt.
- Mỗi câu nói = 1 phụ đề 1,5–2,5 giây: dòng nhỏ (ngữ cảnh) + dòng to (1–3 chữ khóa). Chữ hiện từng từ, mờ→nét.

**Chọn loại thành phần theo nội dung lời nói**
| Khi lời nói có… | Dùng | Nơi |
|---|---|---|
| Hook 4 giây đầu có con số/khái niệm chính | `big_behind` (chữ đỏ khổng lồ sau người) + phụ đề `redbox` "Đừng bỏ qua" | A-roll |
| Giới thiệu người nói | `lower_third` 0,4 → 4,5 giây | A-roll |
| Nhắc văn bản pháp lý (Luật, Nghị định, Thông tư) | `doc_chip` ở trên đầu | A-roll |
| "Bao gồm / không bao gồm", đúng/sai | `toggles` (công tắc xanh/đỏ) | A-roll |
| Từ cảnh báo mạnh ("cộng sai", "nhảy bậc") | `shout` chữ đỏ nghiêng, có impact (tối đa 2 lần/video) | A-roll |
| Một con số, ngưỡng, mốc thời gian | card `stat` | Card |
| Quy trình, chuỗi nguyên nhân → hệ quả | card `flow` (2–4 icon tròn nối mũi tên) | Card |
| So sánh 2–3 con số | card `bars` | Card |
| 2–4 quy định/điểm cần nhớ | card `list` (thẻ 01, 02…) | Card |
| Một khái niệm/tài sản | card `icon` | Card |
| Kết video | `checklist` "TÓM LẠI" + phụ đề redbox kêu gọi hành động | A-roll |

**Phụ đề**
- `redbox`: tối đa 1 lần mỗi 15 giây, dành cho hook, con số quan trọng, kêu gọi hành động.
- `reditalic`: từ chỉ mất mát/rủi ro ("mất quyền lợi", "sai", "phạt").
- Thời điểm card trong spec trùng với câu nói về nội dung đó; `at` của từng thành phần = lúc người nói đọc tới con số hay ý đó.

## 3. Âm thanh
- Giọng: lọc ồn tần thấp, nén, chuẩn hóa -14 LUFS (video mẫu đo được -14,0 LUFS, LRA 3,1).
- Nhạc nền: video mẫu có nhạc rất nhỏ (thấp hơn giọng khoảng 35 dB, nhịp đều ~3,7 giây). Skill **không kèm nhạc**. Chỉ dùng nhạc người dùng có quyền sử dụng (thư viện miễn phí bản quyền, nhạc thương mại của CapCut…): `"audio": {"music": {"file": "nhac.mp3", "gain_db": -24, "duck": 0.55}}`.
- SFX tự sinh, không cần file: whoosh khi chuyển card, pop khi thành phần hiện, impact cho `shout`. Tắt bằng `"sfx": false`.

## 4. Quy tắc cứng
1. Không dùng tên, logo, slogan hay hình ảnh của kênh khác. Lower-third luôn là tên của người dùng.
2. Không dùng nhạc hay SFX có bản quyền nếu người dùng không xác nhận có quyền.
3. Con số và văn bản pháp lý trên card phải khớp lời nói và đã được xác minh. Nếu video có nội dung luật, phối hợp skill `kich-ban-video-tin-vui-phap-ly` để kiểm tra.
4. Luôn dựng thử 15 giây và xem khung hình trước khi dựng bản đầy đủ.
5. Nói rõ giới hạn với người dùng: font thay bằng Be Vietnam Pro, chuyển động là mô phỏng gần đúng, chất lượng tách người phụ thuộc ánh sáng và nền.
