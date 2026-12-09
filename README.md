# Video Agent HCNS – Dựng video Dark Motion

Agent (skill Claude) dựng video dọc 1080×1920 phong cách **Dark Motion** cho kênh kiến thức HR/Tài chính: A-roll người nói + card nền tối, phụ đề chữ hiện mờ→nét, số liệu đỏ, SFX tự sinh, âm lượng chuẩn -14 LUFS.

> Không đưa video gốc, file giọng nói, phụ đề có thông tin cá nhân lên đây (đã chặn sẵn trong `.gitignore`).

## 1. Trong repo có gì
| Thư mục / file | Vai trò |
|---|---|
| `SKILL.md` | "Bộ não" của agent: quy trình 10 bước, quy tắc biên tập, quy tắc cứng |
| `scripts/jumpcut.py` | Cắt khoảng lặng, nói liền mạch |
| `scripts/srt2spec.py` | Biến phụ đề .srt thành `spec.json` |
| `scripts/segment.py` | Tách người khỏi nền (mask) để đặt chữ khổng lồ sau người |
| `scripts/render.py` | Dựng toàn bộ video |
| `scripts/mix_audio.py` | Chuẩn hóa giọng, nhạc nền tự hạ, SFX |
| `references/` | Quy chuẩn phong cách, cấu trúc spec, spec mẫu (BHXH part-time) |
| `assets/fonts/` | Font Be Vietnam Pro (giấy phép OFL) |

## 2. Cài đặt trên máy Windows (làm 1 lần)
| Bước | Việc | Lệnh |
|---|---|---|
| 1 | Cài Python 3.10+ (tick "Add to PATH") | tải tại python.org |
| 2 | Cài ffmpeg | `winget install ffmpeg` |
| 3 | Cài thư viện | `pip install pillow numpy` |
| 4 | (Tùy chọn) tách nền | `pip install mediapipe opencv-python` |
| 5 | Tải repo về | `git clone <link repo>` |

## 3. Cách dùng nhanh
| Bước | Việc | Lệnh |
|---|---|---|
| 1 | Cắt khoảng lặng | `python scripts/jumpcut.py raw.mp4 -o aroll.mp4` |
| 2 | Xuất phụ đề SRT từ CapCut/Whisper theo `aroll.mp4`, đánh dấu `*to*`, `[hộp đỏ]`, `_đỏ nghiêng_` | |
| 3 | Tạo spec | `python scripts/srt2spec.py phude.srt -o spec.json --aroll aroll.mp4` |
| 4 | Thêm card/overlay vào spec (Claude làm theo `SKILL.md`) | |
| 5 | Dựng thử 15 giây | `python scripts/render.py spec.json -o preview.mp4 --preview 0-15` |
| 6 | Dựng bản đầy đủ | `python scripts/render.py spec.json -o final.mp4` |

Trang giới thiệu: https://video-agent-hcns.vercel.app

Dùng với Claude: tải thư mục này lên dạng skill (Settings → Capabilities → Skills) hoặc đặt vào `~/.claude/skills/video-dark-motion-hr/` khi dùng Claude Code, rồi nói "dựng video dark motion".

## 4. Việc đang chờ cải tiến (chưa có trong bản 1.0)
| # | Cải tiến | Lý do |
|---|---|---|
| 1 | Không cắt nhầm chữ thanh ngang ("tư", "hai", "ba") khi bỏ tiếng "ờ" – phải đối chiếu lời thoại | Lỗi gặp khi dựng thực tế |
| 2 | Cập nhật `segment.py` theo API mediapipe mới | Bản mediapipe mới bỏ hàm tách nền cũ |
| 3 | Khử ồn giọng nói mạnh hơn | Góp ý từ các bản dựng |

## 5. Vòng phản hồi (feedback loop)
Mọi góp ý sau mỗi bản dựng được ghi vào một Google Sheet theo dõi lỗi nội bộ (không công khai).

Mỗi khi chốt cải tiến từ Sheet → sửa `SKILL.md`/script → commit với ghi chú phiên bản (khớp tab `Lich_su_phien_ban`).

## 6. Lịch sử phiên bản
| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 1.0 | 09/12/2026 | Đưa skill lên GitHub |
