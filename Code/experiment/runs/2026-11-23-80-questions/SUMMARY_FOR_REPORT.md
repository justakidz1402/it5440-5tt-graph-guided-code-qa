# Kết quả IT5440 – 5TT trên bộ 80 câu gốc

**Provisional / awaiting company validation.** Gold đang ở trạng thái DRAFT.

## Retrieval

400/400 lượt truy xuất trong lần chạy mới, 80 mỗi cấu hình. Cả năm dùng cùng ngân sách
3.000 token. CSV và JSON có thể dùng riêng trong workspace nội bộ.

| Cấu hình | Symbol recall | CI bootstrap 95% | Token TB | Độ trễ TB (s) |
|---|---:|---:|---:|---:|
| B0 | 0,575 | [0,484; 0,663] | 2.942 | 0,007 |
| B1 | 0,639 | [0,557; 0,721] | 2.950 | 0,305 |
| B1f | 0,849 | [0,793; 0,901] | 2.958 | 0,045 |
| B2 | 0,598 | [0,505; 0,680] | 2.799 | 0,073 |
| B3 | 0,856 | [0,797; 0,913] | 2.964 | 0,051 |

Bảng đầy đủ trong `metrics_breakdown.json` gồm từng loại 20 câu và nhóm chung,
với `sym_recall`, `all_found`, `file_recall`, `ctx_precision`, MRR, hit@1/3/5,
token và latency. Độ trễ là quan sát từ một lượt tuần tự trên một máy.
Các cấu hình chạy theo thứ tự cố định, nên hiệu ứng phần cứng, tải và cache có thể ảnh hưởng khi so sánh.

| So sánh ghép theo 80 câu | Chênh lệch symbol recall | CI bootstrap ghép cặp 95% | Wilcoxon hai phía |
|---|---:|---:|---:|
| B2 − B1 | −0,0415 | [−0,1673; 0,0799] | 0,4652 |
| B3 − B0 | +0,2811 | [0,1806; 0,3863] | 5,84e−6 |
| B3 − B1 | +0,2172 | [0,1444; 0,2930] | 1,89e−6 |
| B3 − B1f | +0,0076 | [−0,0339; 0,0415] | 0,6086 |
| B3 − B2 | +0,2588 | [0,1607; 0,3533] | 1,62e−5 |

Các p-value trên chưa hiệu chỉnh đa so sánh. Wilcoxon ghép cặp dùng độ chính xác bốn chữ số
của metric được lưu. B3 có symbol recall trung bình cao nhất trong lượt này. Khoảng tin
cậy B3−B1f chứa 0 và dữ liệu hiện tại chưa cho thấy lợi ích rõ ràng của đồ thị
khi giữ nguyên loại đơn vị bằng chứng hàm/lớp.

## Phạm vi suy luận

- Gold do nhóm nghiên cứu soạn và chưa được doanh nghiệp duyệt. Chạy `goldtools.py check`
  xác minh vị trí symbol. Tên định danh xuất hiện trong câu hỏi có thể giúp truy xuất từ khóa
  và làm tăng metric nhắc tên symbol.
- Một snapshot, một mô hình nhúng và một mô hình trả lời giới hạn khả năng khái quát.
  Công cụ dùng cửa sổ embedding 512 token với truncation và dùng ước lượng ký tự cho ngân sách.
- Symbol recall đo bao phủ bằng chứng. Độ đúng câu trả lời cần điểm thật và Kappa.
  Khảo sát và user study RQ3 đang chờ người tham gia.
- Kết quả trước là pilot 32 câu, 160 lượt. Bản sao lưu pilot giữ nguyên. Các bảng trên
  sử dụng riêng lần chạy 80 câu với embeddings tái tạo.

## Kiểm tra nguồn và cache bổ sung

- 151/151 tệp của corpus nghiên cứu cũng khớp cây HAFT-Trucking được Git theo dõi trong checkout hiện tại.
- Cả hai ma trận embedding mới hữu hạn, float32, 1.024 chiều. So theo từng dòng với cache pilot,
  cosine trung vị > 0,99999, nhưng cosine thấp nhất trong ma trận symbol là 0,4381.
  Kết quả mới dùng hoàn toàn cache tái tạo, vì hai cache không trùng byte và có sai khác số ở một số vector.
- Toàn bộ 32 ID của pilot nằm trong 80 ID hiện tại. Lượt 80 câu dùng dữ liệu kết quả mới,
  nhưng bộ câu hỏi có phần chồng lấp với giai đoạn phát triển. Báo cáo không xem 80 câu
  là tập ngoài mẫu độc lập hoàn toàn với pilot.

## Kết quả sinh và bàn giao

- Ollama 0.40.17, `qwen2.5-coder:3b`, temperature 0, seed 42, num_ctx 8192. Lượt chính giữ repeat penalty mặc định.
- Lượt sinh chính có 400/400 dòng đã lưu. Số phiên dỡ mô hình do lỗi lặp token được ghi trong log là 3.
- Độ nhạy B3 gồm 36 tổ hợp. Symbol recall từ 0.8474 đến 0.8771.
  B3 chính giữ α = 0,5, γ = 0,5, 5 seeds và 2 hops. Phân tích độ nhạy dùng để mô tả biến động.

| Cấu hình | Số câu | Prompt token TB | Output token TB | Thời gian sinh TB (s) |
|---|---:|---:|---:|---:|
| B0 | 80 | 2595.0 | 126.3 | 6.15 |
| B1 | 80 | 2566.6 | 127.1 | 4.31 |
| B1f | 80 | 2656.5 | 124.6 | 3.98 |
| B2 | 80 | 2585.6 | 122.3 | 2.62 |
| B3 | 80 | 2620.4 | 130.1 | 2.74 |

Thời gian sinh bao gồm lần nạp mô hình khi cần và chịu ảnh hưởng của thứ tự chạy.

Đã xác minh hai CSV có 400 dòng trống mỗi tệp. Hai người chấm nhận tệp riêng. Kappa và điểm correctness chờ dữ liệu thật.
