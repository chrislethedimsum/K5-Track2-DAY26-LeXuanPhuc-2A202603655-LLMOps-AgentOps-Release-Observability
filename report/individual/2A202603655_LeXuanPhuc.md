# Báo cáo cá nhân · Day26 Release gate — LeXuanPhuc-2A202603655

> Trạng thái: đã hoàn thành code CP1–CP5, hai bonus, thực nghiệm offline và CI thật trên GitHub. Chưa hoàn thành bằng chứng Langfuse vì chưa có key. Các report hiện có đều ghi `traced: false`, `trace_id: null`; không dùng chúng để nhận là đã đạt phần trace trực tuyến. Đây là bản báo cáo cần bổ sung ảnh/trace trước khi nộp đầy đủ.

## 1. Thông tin

- Họ tên: Lê Xuân Phúc.
- MSSV: `2A202603655`, trùng `student.yaml`.
- Email: chưa cung cấp.
- Repository: [K5-Track2-DAY26-LeXuanPhuc-2A202603655-LLMOps-AgentOps-Release-Observability](https://github.com/chrislethedimsum/K5-Track2-DAY26-LeXuanPhuc-2A202603655-LLMOps-AgentOps-Release-Observability).
- Dataset chính: `ds-5db8ce9698`, 20 ticket; dataset peak dùng cho eval: `ds-baf572ae6d`, 20 ticket.
- Môi trường: macOS 15.7.8 arm64, Python 3.12.16, `.venv`; CI chạy Ubuntu / Python 3.11.
- Thư viện CP1 đã kiểm tra: google-adk 2.16.1, Langfuse 4.18.0, openinference-instrumentation-google-adk 1.1.12.
- Ngày thực nghiệm: 12/12/2026. Giờ trong báo cáo là GMT+7; audit lưu UTC.

MSSV cố định chọn tập ticket và lỗi hotfix riêng; không đổi MSSV giữa các lần chạy. Mock dùng seed theo ticket và đặc điểm bundle, nên chạy lại cùng bundle/tập dữ liệu cho cùng output, metric. Đã chạy lại 13 report eval, so cả metric và từng output; kết quả khớp, xem [verification.txt](../../submission/evidence/verification.txt).

## 2. CP1 — Trace agent ADK

Đã hoàn thiện TODO 2–7:

- `GoogleADKInstrumentor().instrument()` ghi span của ADK.
- `hello_agent` đăng ký `say_hello`; instruction yêu cầu luôn gọi tool khi chào.
- Example 2 dùng tên `hello-agent-request`, tags `google-adk`, `cookbook`, metadata `example: named-trace`.
- Workflow `START → researcher → writer`; `researcher.output_key=research_facts`, writer đọc `{research_facts}` từ session state.
- Example 4 tạo trước trace ID bằng `Langfuse.create_trace_id()`, truyền vào observation `adk-request` và score `user-feedback=1`, `NUMERIC`, comment `The answer was helpful.`

Theo lựa chọn dùng OpenAI, CP1 có adapter `OpenAILlm`, nhận `ADK_PROVIDER=openai`, `OPENAI_API_KEY`, `OPENAI_MODEL`. Mặc định model là `gpt-4.1-mini`; vẫn hỗ trợ Gemini. Cài dependency bổ sung bằng `python -m pip install 'google-adk[openai]'`. Việc thêm provider này chỉ phục vụ CP1, không thay model mock của CP2–CP5 và không sửa `requirements.txt` của đề.

Đã kiểm tra dựng Agent/Workflow với adapter OpenAI và API tạo trace ID, chưa gọi model thật. [Log chạy CP1](../../submission/evidence/cp1-startup.txt) dừng vì thiếu `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `OPENAI_API_KEY`. Chưa có 4 trace ID/ảnh Example 1–4. Cần bổ sung sau khi cấu hình key; không suy diễn rằng đã phát sinh trace từ kiểm tra dựng object.

`propagate_attributes` gắn thuộc tính vào OpenTelemetry context của luồng thực thi. `run_async()` chạy trong async context đang bao quanh nên span agent/LLM/tool nhận được thuộc tính đó. `run()` là cầu nối đồng bộ có thread/event loop riêng; ở các phiên bản cũ context có thể không được truyền qua thread. Với ADK 2.16.1 đã cài, source `Runner.run` có `contextvars.copy_context().run`, nên không thể khẳng định mọi bản ADK đều làm mất context khi dùng `run()`. Vẫn dùng `run_async()` theo đề để tránh phụ thuộc cầu nối và giữ context rõ ràng. Chưa có trace thực tế để minh họa nhận định này.

## 3. CP2 — Release unit và baseline

Digest v1: `sha256:417e8368e80dc27a`; nhãn version: `v1-417e8368`.

Digest bao gồm đúng các trường có mặt trong `model`, `params`, `prompt`, `tools`. Các trường mô tả như `name`, `description`, `commit_message` không ảnh hưởng hành vi nên không nằm trong digest. JSON chuẩn hóa với `sort_keys=True`, `ensure_ascii=False`, dấu phân cách cố định, sau đó SHA-256 và lấy 16 ký tự hex đầu. Key lồng nhau cũng được sắp xếp; thứ tự phần tử list được giữ vì có thể mang ý nghĩa hành vi.

[Report baseline v1](../../submission/reports/eval-v1-417e8368.json):

| Metric | Baseline v1 |
|---|---:|
| n / scored / coverage | 20 / 20 / 100% |
| category accuracy | 100% |
| priority accuracy | 55% |
| escalate accuracy | 80% |
| score | 0.783333 |
| JSON hợp lệ | 100% |
| tool error | 0% |
| p95 latency | 1062.4 ms |
| cost/item | $0.000064 |

Field yếu nhất là **priority: 11/20 đúng**. Hai ví dụ trực tiếp từ report và gold của dữ liệu:

| Ticket | Gold priority | Output v1 | Vấn đề |
|---|---|---|---|
| T002 | P2 | P3 | Ticket sai địa chỉ cần xử lý bị hạ ưu tiên |
| T021 | P1 | P3 | Hàng hỏng nghiêm trọng bị xếp mức thấp nhất |

Hai item hiện có `trace_id: null`. Đây là bằng chứng output offline, chưa thay thế hai trace và ảnh lọc version mà CP2 yêu cầu.

Version là bất biến: file bundle cũ phải khớp digest đã đăng ký. CLI `_production_bundle` tính lại digest; nếu khác registry thì dừng với thông báo file đã bị sửa sau đăng ký và yêu cầu tạo bundle mới. Không thay đổi `v1.yaml` đã đăng ký. Đã xác nhận file gốc còn nguyên và các digest trong registry khớp file ở [verification.txt](../../submission/evidence/verification.txt). Giữ version bất biến giúp rollback khôi phục chính xác cấu hình; nhãn `production` được phép di chuyển giữa các version.

## 4. CP3 — Eval gate

Lần thiếu mẫu:

```bash
python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10.json
```

Kết quả **INCONCLUSIVE**, exit code 2: candidate `n=10 < min_samples=15`. Cả 10 ticket đã chấm nhưng tổng số mẫu chưa đủ. [Log](../../submission/evidence/cp3-gate-inconclusive.txt), [gate JSON](../../submission/reports/gate-inconclusive.json).

Lần đổi temperature trong [scratch/v1-temp.yaml](../../scratch/v1-temp.yaml): `0.2 → 0.8`, giữ nguyên các trường còn lại quyết định hành vi.

```bash
python src/run.py eval --bundle scratch/v1-temp.yaml --out submission/reports/eval-v1-temp.json
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp.json
```

Kết quả **FAIL**, exit code 1: score từ `0.783333 → 0.700000`, `score_drop=0.083333 > 0.02`. JSON vẫn 100%, tool error 0%, latency ratio 1, cost ratio 1; chỉ score_drop hỏng. [Log](../../submission/evidence/cp3-gate-scratch.txt), [report candidate](../../submission/reports/eval-v1-temp.json).

INCONCLUSIVE là chưa đủ bằng chứng, ví dụ thiếu metric/None, thiếu mẫu, coverage thấp hoặc mẫu số baseline không dương. FAIL là đủ bằng chứng để kết luận vi phạm policy. Cho INCONCLUSIVE đi tiếp sẽ biến việc judge chưa chấm xong thành đường né kiểm tra. Code kiểm cả baseline lẫn candidate trước, ưu tiên INCONCLUSIVE và không chia cho số 0. Khi đủ bằng chứng, luôn tính đủ 5 check, mỗi check hỏng có lý do riêng.

So với baseline giữ được chất lượng đã có. Một candidate có score 0.93 vẫn có thể giảm 3 điểm % so với baseline 0.96, vượt ngân sách giảm 2 điểm %, dù vẫn trên một ngưỡng tuyệt đối như 0.8. Test riêng kiểm tình huống này; ví dụ thực nghiệm scratch cũng cho thấy giảm 8.33 điểm % trong khi JSON và tool vẫn đạt.

## 5. CP4 — Candidate và phát hành

[V2](../../release/bundles/v2.yaml) giữ `logix-mini`, temperature 0.2, max_tokens 256 và tool schema của v1. Prompt thêm luật P1/P2/P3, điều kiện `escalate` và ví dụ hàng hỏng khẩn cấp để xử lý điểm yếu priority ở CP2.

Digest: `sha256:9ca4fd8312660432`. [Report promote candidate](../../submission/reports/rel-746e15cb06-candidate.json), [gate](../../submission/reports/rel-746e15cb06-gate.json).

| Metric | v1 | v2 | Thay đổi |
|---|---:|---:|---:|
| score | 78.3333% | 95% | +16.6667 điểm % |
| category accuracy | 100% | 100% | 0 |
| priority accuracy | 55% | 95% | +40 điểm % |
| escalate accuracy | 80% | 90% | +10 điểm % |
| JSON hợp lệ | 100% | 100% | 0 |
| tool error | 0% | 0% | 0 |
| p95 latency | 1062.4 ms | 1125.6 ms | +63.2 ms (+5.95%) |
| cost/item | $0.000064 | $0.000088 | +$0.000024 (+37.5%) |

Prompt dài hơn làm tăng token đầu vào. Latency ratio `1.059488 <= 1.3`; cost ratio `1.375 <= 2.0`, còn dư lần lượt khoảng 24.05 và 62.5 điểm % so với mức tăng tối đa. Không đổi sang model pro. Đây là cost/latency mô phỏng trong lab, không phải hóa đơn hay latency thực đo của OpenAI.

- `rel-66fe3fcbf1`: **paused**, chạy `--judge-timeout 0.3`, baseline và candidate chỉ chấm 12/20, coverage 0.6 < 0.9. Production vẫn v1. [Log](../../submission/evidence/cp4-release-paused.txt).
- `rel-746e15cb06`: **promoted**, đủ 20/20 và 5 check PASS. Production v2. [Log](../../submission/evidence/cp4-release-promoted.txt).
- [PR #1](https://github.com/chrislethedimsum/K5-Track2-DAY26-LeXuanPhuc-2A202603655-LLMOps-AgentOps-Release-Observability/pull/1): check xanh, đã merge. [Actions run](https://github.com/chrislethedimsum/K5-Track2-DAY26-LeXuanPhuc-2A202603655-LLMOps-AgentOps-Release-Observability/actions/runs/48949248329), [ảnh](../../submission/evidence/cp4-actions-green.png), [log gốc](../../submission/evidence/cp4-github-actions.txt).

So cùng ticket T002: v1 trả P3 sai, v2 trả P2 đúng. T021: v1 P3 sai, v2 P1 đúng. Chưa có ảnh so sánh/trace ID Langfuse vì chưa cấu hình key. Lượt thực nghiệm local diễn ra trước PR; lượt CI độc lập sau đó xác nhận cùng số liệu, không phải bằng chứng triển khai dịch vụ thật.

## 6. CP5 — Báo cáo sự cố hotfix

### Timeline thực nghiệm (GMT+7, 12/12/2026)

| Giờ | Sự kiện | Release ID / bằng chứng |
|---|---|---|
| 14:47:55 | V2 paused vì coverage 60% | `rel-66fe3fcbf1` |
| 14:47:55 | V2 promoted sau eval đầy đủ | `rel-746e15cb06` |
| 14:47:55 | `make-fault` sinh hotfix; gate chặn | `rel-47ab9d5824`, blocked |
| 14:47:55 | Override có reason và ticket | `rel-4df598085e`, override-promoted |
| 14:47:55–56 | Eval production v3 xác nhận regression | `eval-production-hotfix.json` |
| 14:47:56 | Rollback production về v2 | `rel-aa340f82ed` |
| 14:53:47 | Merge PR v2 sau check xanh | PR #1 |
| 14:56:01 | CI hotfix exit 1, không merge | PR #2 / Actions run 48949537733 |

Các thao tác local diễn ra rất nhanh vì mock không gọi LLM/mạng. Audit chỉ lưu tới giây; thời gian tiến trình rollback được đo riêng.

Hotfix digest `sha256:6f7f8354df2317e7`, commit message “Đồng bộ naming camelCase theo Order API v2”. [Diff](../../submission/evidence/cp5-diff.txt) chỉ ra trường pinned thay đổi là `tools`: `lookup_order.parameters.order_id` bị đổi thành `orderId`. Model, decoding và prompt vẫn như v2. Đã xác nhận hotfix khớp đúng output `make-fault` theo MSSV, không chỉnh file sinh ra.

Backend vẫn cần `order_id`, nên schema mới gây lỗi tool. [Report bị chặn](../../submission/reports/rel-47ab9d5824-candidate.json) cho thấy các ticket cần lookup đều `tool_error: true`. Hai biểu hiện cụ thể:

| Ticket | Gold | v2 | Hotfix | Latency/tool |
|---|---|---|---|---|
| T002 | priority=P2 | P2 | P3 | `needs_lookup=true`, hotfix tool_error=true |
| T039 | priority=P1 | P1 | P2 | `needs_lookup=true`, hotfix tool_error=true |

Chuỗi bằng chứng hiện tại là diff schema → item tool_error và priority sai → metric/gate hỏng. Chưa có hai span tool Langfuse; cần bổ sung trace trên T002/T039 sau khi chạy trực tuyến, bao gồm thông báo backend thiếu `order_id`.

| Check / metric | v2 | Hotfix | Ngưỡng / kết quả |
|---|---:|---:|---|
| score | 0.95 | 0.85 | drop 0.10 > 0.02: FAIL |
| priority accuracy | 95% | 65% | giảm 30 điểm % |
| tool_error_rate | 0 | 1.0 | 1.0 > 0.05: FAIL |
| p95 latency | 1125.6 ms | 2145.6 ms | ratio 1.906183 > 1.3: FAIL |
| json_valid_rate | 1.0 | 1.0 | >= 0.95: PASS |
| cost/item | $0.000088 | $0.000088 | ratio 1.0 <= 2.0: PASS |

[PR #2](https://github.com/chrislethedimsum/K5-Track2-DAY26-LeXuanPhuc-2A202603655-LLMOps-AgentOps-Release-Observability/pull/2) có check đỏ, **không merge**. [Ảnh Actions đỏ](../../submission/evidence/cp5-actions-red.png), [log gốc](../../submission/evidence/cp5-github-actions.txt). File hotfix trong bài nộp là artifact điều tra; production cuối vẫn trỏ v2.

**Nếu chỉ giữ các ngưỡng tuyệt đối đang có trong policy:** vẫn bắt được lỗi này vì `tool_error_rate=1.0 > 0.05`, dù JSON 100% hợp lệ. Nếu chỉ kiểm score tuyệt đối 0.8 (ví dụ minh họa, policy hiện không có ngưỡng này), score 0.85 sẽ vượt ngưỡng và bỏ sót mức giảm 0.10. Vì vậy cần cả ngưỡng tuyệt đối lẫn so sánh baseline.

**Override:** tên `emergency-promotion-v1`, ticket `INC-263655`, reason: “Diễn tập yêu cầu phát hành khẩn cấp; chấp nhận tạm thời regression đã biết để kiểm chứng rollback trong lab”. Audit vẫn giữ decision FAIL, action đổi thành override-promoted, không ghi đè kết quả gate. Trong vận hành thật cần người phê duyệt chịu trách nhiệm, reason/ticket hợp lệ, thời hạn override, theo dõi sau phát hành và đích rollback rõ ràng; không dùng áp lực thời gian để xóa kiểm tra lỗi.

**Rollback:**

```bash
python src/run.py rollback --to-version 2 --reason "Khôi phục v2 sau khi xác nhận regression của hotfix trên production; kết thúc diễn tập" --ticket INC-263655
```

[Log rollback](../../submission/evidence/cp5-rollback.txt): thời gian tiến trình local **0.054253 giây**. Cần version 2, digest/file bundle còn nguyên, quyền dời nhãn và reason/ticket. Không build lại, không eval lại, không gọi model; chỉ dời `production: 3 → 2` và append audit. Thời gian này đo thao tác registry local, chưa bao gồm hệ thống phân tán, cache hoặc Langfuse mirror. [Status cuối](../../submission/evidence/final-status.txt) xác nhận production v2.

**Phòng ngừa:** thêm contract test cho schema `lookup_order`/backend, yêu cầu review mọi thay đổi pinned field, giữ required CI check trên nhánh chính, chạy canary theo session, theo dõi tool_error và latency theo version. Đề xuất review chính sách/quy trình; không sửa `release/policy.yaml` của đề.

## 7. Bonus

### B1 — Canary sticky

`StickyRouter.assign` ghi cohort đúng một lần; đổi percent chỉ tác động session mới. Abort đặt percent=0, đánh dấu aborted, trả danh sách session canary đã sắp xếp để drain; không chuyển cohort của session đang mở. `end_session` giải phóng assignment.

Ba test trong [test_my_canary.py](../../tests/test_my_canary.py):

1. Gán 300 session ở 5%, sau đó tăng 25% → 50% → 100% → giảm 0%, mọi session cũ vẫn giữ cohort.
2. Abort trả đúng danh sách canary, session mới luôn stable kể cả tăng percent sau abort; canary cũ chỉ đổi sau khi đóng session.
3. Session stable đã đóng có thể được gán canary khi mở lại ở tỉ lệ mới.

Hash ổn định vẫn chưa đủ nếu mỗi lượt so bucket với percent hiện tại: bucket 17 là stable ở 5% nhưng thành canary ở 25%. Lưu assignment mới giữ nguyên bundle trong ticket đang mở.

### B2 — Drift đầu vào

[Log drift](../../submission/evidence/bonus-drift.txt): **PSI=0.6028310848**, mức `drift` (>0.2).

| Category | Main của MSSV (20) | Toàn bộ peak (40) |
|---|---:|---:|
| giao_tre | 30% | 57.5% |
| hang_hong | 25% | 5% |
| sai_dia_chi | 30% | 17.5% |
| hoan_tien | 10% | 10% |
| khac | 5% | 10% |

Lệnh `drift` dùng toàn bộ 40 ticket peak. Lệnh `eval --dataset peak` chọn 20 ticket theo MSSV, không phải chính tập 40 ticket dùng tính PSI; tránh diễn giải hai tập thành một. [Report eval peak](../../submission/reports/eval-v2-peak.json) với cùng digest v2 cho score `0.916667` so với main `0.95`, category 85% so với 100%, priority 95% không đổi, escalate 95% so với 90%, JSON 95% so với 100%, p95 1133.3 ms, cost/item $0.000088.

Bundle không đổi nhưng thành phần/độ khó ticket đổi vẫn làm metric đổi. PSI đo phân phối input, không trực tiếp chứng minh chất lượng giảm do một nguyên nhân duy nhất; tập nhỏ và bộ ticket khác nhau cũng ảnh hưởng metric. Đề xuất watch khi PSI >=0.1, cảnh báo khi >0.2 trên hai cửa sổ liên tiếp, mỗi cửa sổ đủ số mẫu (ví dụ >=200 trong vận hành thật); đối chiếu độ chính xác theo category, tool error và tính mùa vụ trước khi rollback. Đây là đề xuất vận hành, không sửa policy lab.

## 8. Khó khăn và cách xử lý

- Python mặc định máy là 3.15; tạo `.venv` bằng Python 3.12 để kiểm tra với dependency đã cài được. CI dùng Python 3.11 và cũng pass 74 test.
- Chưa có key Langfuse/OpenAI: CP1 dừng đúng ở kiểm tra môi trường; phần eval chuyển sang offline và report tự ghi `traced=false`. Đây là thiếu cấu hình, không phải lỗi 429/503; không nhận miễn phần trace theo quy định lỗi dịch vụ.
- Đổi sang OpenAI theo lựa chọn của người học: dùng adapter ADK chính thức, thêm dependency qua lệnh cài riêng, vẫn giữ nguyên mock và file requirements của đề. Chưa kiểm thử request trả phí thực tế.
- ADK mới đã copy context cho `run()`: ghi rõ khác biệt phiên bản khi giải thích, không khẳng định tuyệt đối trái với source đang dùng.
- Chụp GitHub bằng driver GUI gặp giới hạn attach profile/background window. Dùng trình duyệt headless độc lập để chụp trang công khai, kiểm tra ảnh Success/Failure; tải log CI gốc qua `gh`. Không sửa cài đặt bảo mật trình duyệt.

## 9. Tự đánh giá

Ước lượng tạm thời, chưa phải điểm chấm; test ẩn và nội dung vấn đáp do coach quyết định:

| Tiêu chí | Tự chấm | Lý do |
|---|---:|---|
| C1 | 0/10 | Code xong, thiếu 4 trace và giải thích có trace của mình |
| C2 | 11/15 | Digest/baseline có thể chạy lại; thiếu bằng chứng trace/version trực tuyến |
| C3 | 25/25 | 3 quyết định, đủ 5 check, log 2 thực nghiệm, test biên |
| C4 | 17/20 | V2 PASS, audit đủ, CI xanh; thiếu ảnh so trace |
| C5 | 16/20 | Lỗi/schema/check đúng, CI đỏ, override/rollback; thiếu 2 trace gốc |
| C6 | 5/10 | Tên repo/báo cáo và artifact đủ; thiếu trace, email, nộp LMS do người học thực hiện |
| Tổng tạm | 74/100 | Chưa hoàn thành bằng chứng trực tuyến |
| Bonus | B1: 5/5; B2: 5/5 | Có code, test, log PSI và report peak; còn phụ thuộc test ẩn |

Điều học được: kiểm chất lượng, quyền phát hành và truy vết là ba việc liên quan nhưng khác nhau. Ví dụ hotfix score vẫn 85% và JSON hợp lệ 100%, nhưng 100% lookup lỗi; cần check tool và so baseline mới mô tả đầy đủ tác động. Trạng thái thiếu bằng chứng phải dừng, override vẫn giữ FAIL và luôn để lại đường quay về version tốt.

## 10. Tài liệu tham khảo

- Đề và quy định trong `README.md`, `CHECKPOINTS.md`, `RULES.md`, `RUBRIC.md`, `SUBMISSION.md` của repo; docstring các hàm được giao.
- [Langfuse Google ADK cookbook](https://colab.research.google.com/github/langfuse/langfuse-docs/blob/main/cookbook/integration_google_adk.ipynb) là nguồn mà đề tham chiếu; lần thực hiện này chủ yếu kiểm API bằng package đã cài.
- Source thư viện google-adk 2.16.1: `models/registry.py`, `integrations/openai/_openai_llm.py`, `runners.py`, `workflow/` để kiểm adapter, graph và context propagation.
- Công cụ AI: OpenAI Codex hỗ trợ cài đặt TODO, thêm adapter OpenAI, thiết kế v2, viết test, chạy CLI/CI và soạn báo cáo từ output thật. Người học cần đọc, kiểm tra và giải thích được code trước khi nộp.
- Trạng thái còn lại và lệnh chạy trực tuyến: [ONLINE-REMAINING.md](../../submission/evidence/ONLINE-REMAINING.md).
