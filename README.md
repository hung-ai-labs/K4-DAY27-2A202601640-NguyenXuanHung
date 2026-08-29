# Lab 27 – LangGraph Human-in-the-Loop Churn Risk

Workflow đánh giá khách hàng, tự động thực thi hành động rủi ro thấp và tạm dừng
các hành động cần con người duyệt. Repository có `GraphState`, `AuditEntry`,
`evaluate_customer`, `route_action`, `execute_low_risk_action`,
`execute_high_risk_action`, `MemorySaver`, `interrupt_before`, giao diện approval
bằng Streamlit và audit log dạng JSON.

## Cài dependency

Yêu cầu Python 3.10 trở lên. Tại thư mục repository:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Chạy LangGraph workflow

```bash
python main.py
```

Ví dụ CLI dùng `CUST_HIGH`, graph sẽ dừng trước node rủi ro cao, cập nhật quyết
định Approve rồi resume. Chạy kiểm thử bằng:

```bash
python -m unittest -v test_cases.py
```

## Chạy Streamlit UI

```bash
streamlit run app.py
```

Chọn customer và nhấn **Run Agent**. `CUST_NORMAL` được tự thực thi;
`CUST_HIGH` và `CUST_LOW_CONF` làm graph tạm dừng để hiện approval interface.

## Policy và confidence threshold

- Confidence threshold hiện tại là **0.85 (85%)**. Hành động không thuộc hard
  policy và có confidence `>= 0.85` được tự động thực thi; confidence thấp hơn
  sẽ cần duyệt.
- Hard policy: **`increase_credit_limit` luôn cần human review**, bất kể confidence
  cao đến đâu. Rule này được xét trước threshold trong `route_action`.
- Graph dùng `MemorySaver` và
  `interrupt_before=["execute_high_risk_action"]` để tạm dừng an toàn.

## Approve, Reject và Edit

Khi workflow đang tạm dừng, nhập Reviewer ID rồi chọn:

- **Approve**: giữ nguyên proposed action, resume graph và thực thi.
- **Reject**: resume graph nhưng hủy hành động, không thực thi.
- **Edit**: sửa nội dung tại **Edited action**, sau đó resume và thực thi hành
  động đã sửa.

Nhấn **Submit review** để ghi quyết định vào state và tiếp tục workflow. Một
`thread_id` mới được tạo cho mỗi lần nhấn **Run Agent**, tránh trộn checkpoint.

## Audit log

Mỗi hành động hoàn tất ghi timestamp UTC, customer, agent, action, confidence,
reviewer và decision vào [`audit_log.json`](audit_log.json), nằm ngay tại thư mục
gốc repository. Luồng tự động dùng reviewer `system` và decision `auto_execute`;
luồng human review ghi `approve`, `reject` hoặc `edit`.

