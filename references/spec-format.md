# Cấu trúc spec.json

Mọi thời gian tính bằng giây, theo dòng thời gian của `aroll` (sau khi cắt khoảng lặng). Đường dẫn file tính từ thư mục chứa spec.json.

```json
{
 "canvas": {"w": 1080, "h": 1920, "fps": 30},
 "aroll": "aroll.mp4",
 "mask": "mask.mp4",                       // tùy chọn, cho big_behind
 "audio": {
   "sfx": true, "whoosh_db": -6, "pop_db": -8, "impact_db": -4,
   "music": {"file": "nhac.mp3", "gain_db": -24, "duck": 0.55}   // tùy chọn
 },
 "captions": [ ... ],
 "cards":    [ ... ],
 "overlays": [ ... ]
}
```

## captions
| Trường | Ý nghĩa |
|---|---|
| `start`, `end` | Thời gian hiện |
| `small` | Dòng nhỏ (ngữ cảnh) |
| `big` | Dòng to (1–3 chữ khóa) |
| `style` | `normal` · `redbox` · `reditalic` |
| `times` | (tùy chọn) mảng thời điểm từng chữ, theo thứ tự chữ của small rồi big |
| `sub` | (tùy chọn) dòng xám nhỏ bên dưới |
| `y` | (tùy chọn) vị trí dọc, tỷ lệ H |

Phụ đề tự căn trái trên A-roll và căn giữa trên card.

## cards (nền tối, che A-roll, giọng vẫn chạy)
`{"start": 5.6, "end": 9.8, "elements": [ ... ]}`

| kind | Trường |
|---|---|
| `stat` | `label`, `value`, `unit` (đỏ), `at`, `y` |
| `flow` | `items`: [{`icon`, `label`, `at`}] (2–4 mục), `y` |
| `bars` | `bars`: [{`label`, `value` (số), `text` (nhãn hiển thị), `at`}], `y` |
| `list` | `items`: [{`title`, `sub`, `at`}], `y` |
| `icon` | `icon`, `label`, `at`, `y` |

Icon có sẵn: `home`, `plus`, `warning`, `chart`, `doc`, `check`, `x`, `money`.

## overlays (trên A-roll)
| kind | Trường |
|---|---|
| `big_behind` | `text`, `start`, `end`, `size` (mặc định 330), `y`. Cần `mask` để nằm sau người |
| `lower_third` | `name`, `role`, `start`, `end`, `y` |
| `doc_chip` | `title`, `sub`, `start`, `end`, `y` |
| `toggles` | `items`: [[nhãn, true/false, thời điểm]], `title` (tùy chọn), `start`, `end`, `y` |
| `checklist` | `title` (ví dụ "Tóm lại"), `items`: [[nhãn, true, thời điểm]], `start`, `end`, `y` |
| `shout` | `text`, `start`, `end`, `size` (mặc định 130), `rotate` (mặc định 5), `y` |

Không đặt overlay trong khoảng thời gian có card (overlay chỉ vẽ trên A-roll).
