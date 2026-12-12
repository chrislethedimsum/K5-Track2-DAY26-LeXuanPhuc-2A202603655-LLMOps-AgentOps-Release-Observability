# Kết quả trực tuyến đã xác nhận

Ngày 12/12/2026, MSSV `2A202603655`. CP1 sử dụng OpenAI `gpt-4.1-mini` qua Google ADK; không cần GOOGLE_API_KEY khi `ADK_PROVIDER=openai`. CP2–CP5 dùng mock theo đề và gửi trace thật tới project Langfuse JP.

- CP1: bốn trace, bốn ảnh `cp1-example*.png`; script exit 0 trong `cp1-online.txt`. Root span Example 2/3 có tên đúng, Example 4 có feedback=1.
- 14 report eval online, 270 ticket trace ID khác null, `traced=true`; 270/270 đã tìm thấy qua live observations API, xem `online-trace-verification.txt`. Năm trang phản hồi API được giữ nguyên ở `langfuse-live-api/`.
- Lượt release online: paused → promoted → blocked → override-promoted → rolled-back. Bộ `release/registry.json` và `release/audit_log.jsonl` chính được sinh hoàn toàn bởi CLI của lượt này; bản offline cũ được giữ nguyên ở `offline-release/`.
- Production local và nhãn Langfuse đều về v2 (`sha256:9ca4fd8312660432`). Rollback CLI đo 0.830196 giây.
- PR #1 xanh đã merge; PR #2 đỏ giữ mở, không merge. Ảnh và log gốc GitHub có trong thư mục này.
- 27 report eval online/offline đã replay khớp từng output và metric; 74 test pass. Xem `verification.txt`.

## Chạy lại CP1

Tạo `.env` riêng với `ADK_PROVIDER=openai`, `OPENAI_API_KEY`, `OPENAI_MODEL=gpt-4.1-mini`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL` đúng vùng project. `.env` không nằm trong Git.

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install 'google-adk[openai]'
python src/part1_adk_tracing.py
```

Các lệnh CLI đã chạy được ghi trong `online-*.txt`; report đầu ra giữ nguyên, không sửa tay. Đường dẫn bundle tuyệt đối trong report phản ánh thư mục thực nghiệm tạm; file cùng tên/digest được lưu trong `release/bundles/` hoặc `scratch/` của repo.

## Người học hoàn tất bước nộp

Điền email vào báo cáo, đọc và kiểm tra phần giải thích để có thể vấn đáp, rồi tự nộp link repo trên LMS theo SUBMISSION.md. Phiên này chưa nộp LMS.
