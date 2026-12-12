# Các phần cần bổ sung để có đủ bằng chứng trực tuyến

Code, số liệu offline và CI đã hoàn thành. Chưa có key nên report hiện có ghi `traced: false` và `trace_id: null`. Ảnh GitHub là ảnh thật của các run được dẫn trong báo cáo; chưa có ảnh Langfuse.

## 1. CP1 dùng OpenAI

Trong `.env` ở thư mục gốc repo, điền key thật (không gửi key vào báo cáo hoặc commit):

```dotenv
ADK_PROVIDER=openai
OPENAI_API_KEY=<key của bạn>
OPENAI_MODEL=gpt-4.1-mini
LANGFUSE_PUBLIC_KEY=<public key>
LANGFUSE_SECRET_KEY=<secret key>
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

Chọn đúng URL vùng project Langfuse nếu dùng US/JP. Không cần GOOGLE_API_KEY ở chế độ OpenAI.

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install 'google-adk[openai]'
python src/part1_adk_tracing.py
```

Chụp bốn trace: tool say_hello; hello-agent-request với tags/metadata; research-pipeline với researcher và writer; adk-request với score user-feedback. Ghi trace ID thật vào mục CP1 của báo cáo.

Nếu muốn dùng Gemini, đổi `ADK_PROVIDER=gemini`, điền `GOOGLE_API_KEY` và chọn `GEMINI_MODEL` có quyền truy cập.

## 2. Eval trực tuyến trên trạng thái hiện tại

Các lệnh sau không đổi nhãn production, không sửa report cũ; chúng sinh report mới có trace nếu auth thành công:

```bash
python src/run.py eval --bundle release/bundles/v1.yaml --out submission/reports/online-v1.json
python src/run.py eval --bundle release/bundles/v2.yaml --out submission/reports/online-v2.json
python src/run.py eval --bundle release/bundles/v3-hotfix.yaml --out submission/reports/online-hotfix.json
python src/run.py eval --label production --dataset peak --out submission/reports/online-v2-peak.json
```

Kiểm tra `traced: true` và trace ID không null; mở trên Langfuse để xác nhận dữ liệu đã đến. Lấy T002/T021 minh họa điểm yếu v1, cùng ticket trên v2; T002/T039 minh họa lỗi hotfix. Chụp cây span, version, score, lỗi tool. Cập nhật report với link/ảnh và ID thật. Auth-check thành công chưa bảo đảm toàn bộ trace upload thành công: cần mở dashboard để kiểm chứng.

## 3. Chạy lại đầy đủ release drill với tracing mà không sửa audit cũ

Nếu cần report release có trace, dùng một thư mục chạy mới và để CLI sinh trạng thái từ đầu. Không chỉnh JSON registry/audit/reports hiện có. Có thể sao chép các file input sang thư mục mới, bỏ qua toàn bộ output đã sinh:

```bash
online_dir=$(mktemp -d /tmp/lab26-online.XXXXXX)
cp -R src data release tests student.yaml "$online_dir/"
cp .env "$online_dir/.env"
# Chỉ xóa bản sao của output trong thư mục tạm vừa tạo; bản gốc được giữ nguyên.
rm -f "$online_dir/release/registry.json" "$online_dir/release/audit_log.jsonl"
mkdir -p "$online_dir/submission/reports"
python_bin="$PWD/.venv/bin/python"
cd "$online_dir"
"$python_bin" src/run.py init
"$python_bin" src/run.py eval --label production --out submission/reports/online-v1.json
"$python_bin" src/run.py release --candidate release/bundles/v2.yaml --judge-timeout 0.3
"$python_bin" src/run.py release --candidate release/bundles/v2.yaml
"$python_bin" src/run.py release --candidate release/bundles/v3-hotfix.yaml
"$python_bin" src/run.py release --candidate release/bundles/v3-hotfix.yaml --override emergency-promotion-v1 --reason "Diễn tập khẩn cấp có theo dõi và rollback" --ticket INC-263655
"$python_bin" src/run.py eval --label production --out submission/reports/online-production-hotfix.json
"$python_bin" src/run.py rollback --to-version 2 --reason "Kết thúc diễn tập; phục hồi tool schema hợp lệ" --ticket INC-263655
"$python_bin" src/run.py status
```

Sau khi kiểm tra thành công, lưu nguyên bộ output do CLI sinh vào bài nộp, ghi rõ lượt thực nghiệm nào là lượt trực tuyến và dùng đồng bộ audit/registry/report của lượt đó. Không ghép tay các dòng JSON hay đổi trace ID trong report.

## 4. Trước khi nộp

- Bổ sung trace ID, ảnh Langfuse và email vào báo cáo; đọc lại code và phần giải thích.
- PR #1 đã merge và có check xanh; PR #2 để mở, check đỏ, không merge.
- Có thể cần coach xác nhận việc dùng OpenAI thay Gemini ở CP1 theo yêu cầu môn học.
- Chạy `pytest -q`, `python src/run.py status`, kiểm tra `.env` bị gitignore, rồi commit/push artifact mới.
- Tự nộp link repo trên LMS; chưa có thao tác nộp LMS trong phiên này.
