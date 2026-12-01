# Báo cáo Lab Day 17 — Agent Knowledge Base
**Họ tên:** Đàm Tuấn Linh · **MSSV:** 2A202603624· **Provider / model:** `LLM_PROVIDER=openai`, `MODEL_STRONG=gpt-6-luna`, `MODEL_FAST=gpt-4o`

## 0. Đọc repo (mục 0.1)

1. Vì sao benchmark công bằng giữa các hệ thống? Token của các thread song song được cộng vào đâu?

    **Vì sao benchmark công bằng?** Cả 6 hệ thống đều gọi LLM qua cùng một hàm `llm.chat()` (`kb/llm.py`), cùng model và cùng `max_tokens`; phần sinh câu trả lời cũng dùng chung `generate()` và `ANSWER_SYSTEM` (`kb/flat_rag.py`). Vì vậy chỉ có *context* đưa vào là khác, và chênh lệch accuracy phản ánh cách truy hồi/tổ chức tri thức chứ không phải do chỉnh prompt. Ngoài ra: (a) cache theo hash của (model, system, prompt, max_tokens) giúp chạy lại ổn định, và cache hit vẫn cộng lại latency gốc nên số đo không bị méo; (b) `run_one` gọi `reset_usage()` trước khi chấm, nên chi phí của judge không bị tính vào hệ thống.

   **Token của thread song song được cộng vào đâu?** `Usage` được lưu theo từng thread (`threading.local()`). Trong `llm.imap`/`pmap`, mỗi worker bắt đầu với bộ đếm sạch; khi xong, bộ đếm của worker được gộp (`_merge`, dưới `_lock`) vào bộ đếm của thread gọi (`parent`). Nhờ vậy token, số lời gọi và thời gian của các lời gọi con được cộng dồn vào đúng câu hỏi/đúng bước index đang chạy, không mất và không đếm trùng.
2. Metadata của một trang trong `data/raw/`; `prev/next`, `links`, `symbols` dùng ở phần nào?

    **Metadata của một trang trong `data/raw/`.** Mỗi trang là một file `.md` với phần front-matter do `kb/crawl.py` sinh ra (`render()`), gồm 7 trường: `url`, `title`, `section` (thư mục đầu tiên dưới `graph-nexus/`, riêng timeline tách thành `timeline-js` / `timeline-react`), `prev`, `next`, `links`, `symbols`. Khi đọc lại bằng `read_page()`, thêm trường `slug` (tên file) và `markdown` (phần thân).

   Cách dùng ở các phần sau:
   - `title`, `section`, `slug`: gắn vào từng chunk ở Part 2 (`_chunk`, breadcrumb `Title > H2 > H3`); `section` cũng dùng ở Part 4 để chỉ so near-duplicate giữa các section khác nhau (js vs react), và ở Part 5 để tạo node/cạnh `IN_SECTION`.
   - `prev/next`: Part 5 tạo cạnh `NEXT` giữa các trang; Part 3 (`tool_follow_links`) thêm trang `next` vào danh sách trang liên kết.
   - `links`: Part 3 (`follow_links`: liệt kê các trang được liên kết để agent đi tiếp một bước) và Part 5 (cạnh `LINKS_TO`, chỉ nối tới trang có tồn tại).
   - `symbols`: Part 5 (node `sym:` + cạnh `MENTIONS` và `MEMBER_OF`, ví dụ `Chart.load` → `Chart`), rồi Part 6 dùng để khớp thực thể làm seed; đây là "mention" miễn phí, không cần LLM.
3. Các loại câu hỏi trong `questions.json`; loại nào bạn đoán flat RAG sẽ thua (ghi lại để đối chiếu ở mục 7)?

     **Dự đoán flat RAG thua** (để đối chiếu ở mục 7):
   - `conflict` (q11): top-k BM25 dễ chỉ lấy một phía (trang PDF Export nói "không có dependency", trong khi Security/Upgrading/Third-party Libraries nói dùng PDFKit), nên flat có xu hướng chọn một bên thay vì chỉ ra mâu thuẫn. Wiki (có mục `CONFLICT:`) và graph nhiều khả năng tốt hơn.
   - `multi_hop` và `cross_component` (q06, q09, q10, q14, q17, q18, q23): đáp án rải trên 2–3 trang, một lượt retrieve có thể bỏ sót một trang. Agentic (`follow_links`) và graph (đi theo quan hệ) có lợi thế.
   - `aggregation` (q07, q21): cần gom nhiều ý trong một trang/nhiều chunk; flat có thể thiếu một vài mục.
   - `unanswerable` (q24, q25): flat dễ bịa câu trả lời từ chunk gần nghĩa nhất, trong khi agentic có tín hiệu "sufficient = False" để từ chối.
   - Dự đoán flat *tốt* ở `single_hop`, vì câu hỏi nêu đúng tên API/option và BM25 + tokenizer tách camelCase khớp tốt.

## 1. Khám phá corpus

### 1.1. Phân bố tài liệu

| Section | Số trang |
|---|---:|
| about | 5 |
| basics | 8 |
| best-practices | 7 |
| examples | 13 |
| features | 12 |
| graph-nexus | 3 |
| installing | 10 |
| integrations | 6 |
| site | 1 |
| timeline-js | 24 |
| timeline-react | 21 |
| **Tổng cộng** | **110** |

- Trang ngắn nhất: `examples-teammessages` (105 ký tự).
- Trang dài nhất: `graph-nexus-timeline-js-api` (41.246 ký tự).

### 1.2. Mức độ trùng lặp nội dung

Tổng số cặp có Jaccard ≥ 0.5: **17 cặp**, gồm 1 cặp cùng section và 16 cặp khác section.

**Top 5 cặp gần trùng:**

| Chủ đề chung của Timeline JS và React | Jaccard |
|---|---:|
| handling-time | 0.978 |
| time-zones | 0.967 |
| entities | 0.853 |
| docs | 0.784 |
| architecture | 0.761 |

### 1.3. Các API symbol xuất hiện nhiều trang

| Symbol | Số trang |
|---|---:|
| Chart.load | 12 |
| Chart.layout | 10 |
| Chart.foreground | 8 |
| Chart.setProperties | 6 |
| Graph.neighbours | 6 |

### 1.4. Nhận xét

Corpus có nhiều nội dung gần trùng giữa hai biến thể Timeline JS và React, khiến các chunk tương tự có thể chiếm nhiều vị trí trong top-k, làm giảm tính đa dạng của context hoặc dẫn đến truy xuất sai biến thể. Các API symbol xuất hiện trên nhiều trang và độ dài tài liệu chênh lệch lớn cũng gây khó khăn trong việc xác định đúng chunk chứa ngữ cảnh cần thiết. Thông tin cần thiết để trả lời một câu hỏi có thể nằm rải rác trên nhiều trang, khiến top-k retrieval tìm được một phần bằng chứng nhưng bỏ sót các phần còn lại. Đối với câu hỏi có thông tin mâu thuẫn (conflict), một chunk đơn lẻ có thể chỉ thể hiện một phía, dẫn đến câu trả lời thiếu căn cứ hoặc thiếu toàn diện.
## 2. Chunking, BM25, flat RAG

Đo bằng `get_retriever(strategy).search(question, 6)` ("x/y (#r)" = số gold page trong top-6 / tổng gold, và hạng đầu tiên):

| Câu | Loại | Gold page | `fixed` top-6 | `heading` top-6 |
|---|---|---|---|---|
| q01, q05, q08, q12, q16 (5 câu) | single_hop | 1 gold page mỗi câu | 5/5 (đều #1) | 5/5 (đều #1) |
| q06 | multi_hop | self-links, graph-centrality | 2/2 (#2) | 2/2 (#1) |
| q09 | cross_component | map-mode, combos | 1/2 (#2) | 1/2 (#1) |
| q10 | cross_component | 3d-view, map-mode | 1/2 (#3) | 1/2 (#1) |
| q14 | cross_component | timeline-react/js-migration | 2/2 (#1) | 2/2 (#1) |
| q18 | multi_hop | deprecation-process, upgrading | 1/2 (#2) | 1/2 (#4) |
| q23 | multi_hop | performance, combos, layout-basics | 3/3 (#1) | 3/3 (#1) |
| q11 | conflict | pdf-export, security, third-party-libraries | 2/3 (#2) | **3/3 (#1)** |
| **Tổng (12 câu)** | | | **17/21** | **18/21** |

Ở `single_hop`, hai chiến lược ngang nhau (đều #1); ở câu đa trang, `heading` đẩy gold lên #1 tại q06, q09, q10, q11 và là cách duy nhất lấy đủ 3/3 trang của q11 (trừ q18 bị tụt xuống #4), nhưng cả hai vẫn sót trang thứ hai ở q09, q10, q18 do giới hạn truy hồi một lượt.

**Vai trò breadcrumb và tokenizer:** Breadcrumb `Title > H2 > H3` gắn tên trang vào mọi mục con (như `PDF Export > Dependencies`), giúp BM25 khớp được q11 trong khi `fixed_chunks` cắt rời đoạn văn khỏi tiêu đề nên chỉ đạt 2/3 gold. Tokenizer tách `camelCase` và dấu chấm (`aggregateLinks` → `aggregate`, `links`; `chart.serialize` → `chart`, `serialize`), giúp truy vấn tự nhiên ("link aggregation" ở q16) khớp trực tiếp với tên API.

## 3. Agentic loop

| Câu | Số bước | Chuỗi hành động | Dừng vì |
|---|---:|---|---|
| q01 | 1 | `search(câu hỏi)` → judge: `sufficient=True → answer` | Đủ bằng chứng |
| q13 | 2 | `search` → `search(closed groups replacement in Nexus Timeline 2.0)` → `answer` | Đủ bằng chứng |
| q02 | 4 | `search` → `search(...)` → `open_page(about-performance)` → `open_page(integrations-webgl)` → `search(...)` | Hết `max_steps=4` (`sufficient=False`) |
| q24 | 2 | `search(commercial Nexus license cost)` → `search(Nexus commercial license pricing)` (0 chunk mới) | Bị kẹt (không thêm bằng chứng) |

Cả 3 điều kiện dừng đều xuất hiện (q01 đủ, q24 kẹt, q02 hết bước). Trên 25 câu: 19 câu dừng ở bước 1, 4 câu 2 bước (q07, q13, q17, q24), q25 3 bước, q02 4 bước; không câu nào gọi `follow_links` vì judge luôn chọn `search` lại hoặc `open_page`. So với flat, agentic tốn **2,4 vs 1,0 lời gọi (×2,4)**, **2152/126 vs 999/88 token (×2,15 token vào)** và **3,27 s vs 1,79 s (×1,8)**, đổi lại accuracy tăng **80% → 90%** (nhờ q07, q13, q16). `cost/q` ghi nhận thấp hơn flat (0,0026 vs 0,0029 USD) chỉ do giá placeholder của tier `fast` (`0,10/0,50` USD/1M) thấp hơn nhiều giá thật `gpt-4o`.

## 4. Compiled wiki

- **Dòng `CONFLICT:` tìm được (`data/wiki/_lint.md`):**
  > **export**: **CONFLICT:** PDF export needs no dependency because the PDF writer is built into Nexus [graph-nexus-features-pdf-export] vs PDF export uses PDFKit and can also use SVG-to-PDFKit [graph-nexus-integrations-third-party-libraries].

  **Kiểm chứng trang gốc (`data/raw/`):** `graph-nexus-features-pdf-export.md` (dòng 20) viết *"None. The PDF writer is built into Nexus…"*, còn `graph-nexus-integrations-third-party-libraries.md` (dòng 25, 45, 50) ghi *"PDF export uses PDFKit and can also use SVG-to-PDFKit"* kèm license MIT (dù dòng 20 cùng trang lại nói không có runtime dependency bắt buộc) — mâu thuẫn là **thật**. Ba dòng còn lại trong `_lint.md` (`accessibility`, `dependencies-security`, `map-mode`) chỉ khác sản phẩm/phạm vi áp dụng.
- **Chi phí index wiki (`out/index_costs.json`):** 110 trang → 22 topic (loại 16 near-duplicate); **122 lời gọi, 174 411 token vào / 49 757 token ra**, 432,1 s, **0,4114 USD**.

## 5. Knowledge graph

Tổng **613 node, 1901 cạnh** (Node: Symbol 266, Page 110, Feature 71, Option 37, Value 35, Component 28, Method 16, Mode 15, Section 11, Object 11, Library 7, Event 6; hub lớn nhất: `page:graph-nexus-api-signatures` bậc 168, `basics-combos` 95, `obj:Chart` 69).

| Quan hệ | Số lượng | Lớp |
|---|---:|---|
| MENTIONS (434), LINKS_TO (347), MEMBER_OF (256), IN_SECTION (110), NEXT (95) | 1242 | deterministic |
| MENTIONED_IN (279), RELATED (194) | 473 | derived |
| CONFIGURED_BY (63), PART_OF (51), REQUIRES (37), DEFAULT_IS (21), ALTERNATIVE_TO (5), INCOMPATIBLE_WITH (5), IGNORES (3), REPLACED_BY (1) | 186 | llm |

- **Tỉ lệ triple bị loại:** sai ontology **0%**, sai evidence **0%** (cả 186/186 triple thô từ cache đều hợp lệ; bộ lọc chặn được lỗi định dạng nhưng không chặn được lỗi ngữ nghĩa).
- **3 triple hữu ích nhất (`out/triples.jsonl`):** (1) `PDF export —REQUIRES→ PDFKit` (`third-party-libraries`), giúp graph bắt được mâu thuẫn q11; (2) `map mode —REQUIRES→ Leaflet` (lặp lại ở 3 trang), phục vụ q08–q10; (3) `Layouts —IGNORES→ items inside combos`, nối hai chủ đề của q23. Ngược lại, trần 12 triple/trang làm sót quan hệ của `serialize` (q16) và tương kỵ 3D–map mode (q10).
- **1 triple sai lọt lưới:** `custom shaped nodes —CONFIGURED_BY→ w` (Option), evidence *"set the width (w) and height (h) for rectangles"* (`examples-advancednodestyles`). Lọt vì relation đúng ontology và chuỗi evidence xuất hiện nguyên văn trong trang, nhưng `w` chỉ là thuộc tính con của hình chữ nhật, gây nhiễu khi khớp seed tên ngắn.

## 6. GraphRAG

- **q11:** Seed gồm `ent:pdf export`, `ent:export`, `ent:nexus` và 3 trang (`third-party-libraries`, `about-security`, `basics-architecture`); mở rộng 2 hop được **105 node / 197 cạnh**. Top-6 trang vào context có **2/3 gold** (`features-pdf-export`, `integrations-third-party-libraries`; rớt `about-security`), ít hơn flat (**3/3 gold**). Tuy nhiên graph đạt **1,0** còn flat chỉ **0,5**: context của graph đặt trực tiếp fact *REQUIRES PDFKit* cạnh đoạn *built-in writer*, còn flat xếp `third-party-libraries` ở #1 nên generator kết luận một chiều *"Yes. PDF export requires PDFKit"*.
- **Bỏ hub cut-off (`HUB_DEGREE = ∞`):** Subgraph phình từ **105 → 189 node, 197 → 347 cạnh (+80%)**. Với q11, 6 trang và độ dài context (8506 ký tự) không đổi nhờ trần `MAX_FACTS=40`, `MAX_PAGES=6`; nhưng với câu chạm hub như `api-signatures` (bậc 168) hay `obj:Chart` (69), bỏ cut-off làm tràn các fact lân cận không liên quan.

## 7. Benchmark

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 6% | 0% | 4.73 | 1.0 | 51 / 457 | 0.0047 | 0 |
| flat | 80% | 93% | 1.79 | 1.0 | 999 / 88 | 0.0029 | 0 |
| agentic | **90%** | 92% | 3.27 | 2.4 | 2152 / 126 | 0.0026 | 0 |
| wiki | 58% | 93% | 1.81 | 1.0 | 1457 / 105 | 0.0040 | 0 |
| graph | 76% | 73% | 1.82 | 1.0 | 2017 / 97 | 0.0050 | 0 |
| hybrid | 78% | **98%** | 1.86 | 1.0 | 2203 / 115 | 0.0056 | 0 |

| type | closed_book | flat | agentic | wiki | graph | hybrid |
|---|---|---|---|---|---|---|
| aggregation (n=2) | 0% | 75% | 100% | 50% | 50% | 50% |
| conflict (n=1) | 0% | 50% | 50% | 100% | 100% | 100% |
| cross_component (n=3) | 17% | 100% | 100% | 50% | 50% | 67% |
| multi_hop (n=4) | 12% | 88% | 88% | 75% | 50% | 62% |
| single_hop (n=13) | 4% | 81% | 96% | 46% | 88% | 92% |
| unanswerable (n=2) | 0% | 50% | 50% | 100% | 100% | 50% |

1. **Hệ thống thắng theo loại câu (đối chiếu mục 0.3):**
   - `conflict`: wiki, graph, hybrid thắng tuyệt đối (100% vs 50% của flat/agentic) — **đúng dự đoán** (nhờ dòng `CONFLICT:` và cặp fact đối lập ở q11).
   - `multi_hop` và `cross_component`: **trái dự đoán**, flat và agentic dẫn đầu (88%, 100%) trong khi graph chỉ đạt 50% (điểm 0 ở q14, q17 do subgraph lệch trang). Tính chung nhóm `multi_hop + cross_component + conflict` (8 câu): flat đạt 87,5% > hybrid 69% > graph 56%.
   - `aggregation` và `single_hop`: agentic cao nhất (100%, 96% nhờ bước truy hồi bổ sung ở q07, q13, q16); wiki rớt xuống 46% ở `single_hop` do tóm tắt làm mất chi tiết cú pháp API.
   - `unanswerable`: wiki và graph đạt 100%, còn flat và agentic bịa lệnh `npm install graph-nexus` cho Svelte ở q25 (agentic chưa tận dụng cờ `sufficient=False` để từ chối).
2. **Recall có giải thích được accuracy không?** Không hoàn toàn: wiki có cùng recall 93% như flat nhưng accuracy thấp hơn 22 điểm %; hybrid đạt recall 98% nhưng accuracy (78%) kém agentic (90%, recall 92%). Trường hợp recall = 1 mà điểm = 0 gồm: wiki ở q02, q05, q15, q20, q22 (bản tóm tắt mất chi tiết `GraphNexus.mode("canvas")`), hybrid ở q19 (nhiễu ngữ cảnh dài nên từ chối sai), và flat ở q13, q16 (do lỗi chấm của judge).
3. **Điểm hoà vốn:** Tính theo `n* = C_index / (c_flat - c_sys)`. Vì mỗi câu của wiki (0,0040 USD) và graph (0,0050 USD) đều **đắt hơn** flat (0,0029 USD) do context dài hơn, mẫu số âm (-0,0011 và -0,0021 USD/q) nên **không tồn tại điểm hoà vốn** — càng hỏi nhiều càng tốn hơn flat, không bù được phí index (0,4114 và 1,6859 USD).
4. **Kiểm tra tay 5 câu:** Đồng ý với judge **3/5** câu (`q11` flat = 0,5: thiếu vế mâu thuẫn; `q11` wiki = 1,0: nêu đủ hai nguồn; `q25` agentic = 0,0: bịa hướng dẫn Svelte). **Không đồng ý 2/5** câu: `q16` flat (judge = 0,0 dù nêu đúng `serialize` bỏ qua `aggregateLinks` và cách gắn lại option + handler) và `q13` flat (judge = 0,0 dù liệt kê đủ `lens`, `expand`, `expandedRowId` và 4 giá trị `targetType`, có thể bị nhiễu vì nêu thêm `focus`). Khi judge cùng model với generator, dễ xảy ra *self-preference bias* (ưu ái văn phong của chính mình) và mù chung trước cùng một kiểu suy diễn sai; nếu chấm đúng q13 và q16, flat thực tế đạt ~88%.

**Giới hạn kết quả:** Cỡ mẫu nhỏ (25 câu; `conflict` n=1, `aggregation`/`unanswerable` n=2 nên sai 1 câu lệch 50–100%), chỉ chạy 1 lượt có cache (không đo phương sai), judge dùng cùng model generator (sai 2/5 câu kiểm tay), và `PRICE_FAST_*` trong `.env` là placeholder nên chi phí USD của agentic bị ước tính thấp.

## 8. Khuyến nghị

> *"Với một bộ tài liệu SDK thật của công ty, tôi sẽ chọn **flat RAG trên `heading_chunks` làm mặc định và bật agentic loop cho truy vấn phức tạp**, vì flat đạt 80% accuracy (≈88% sau kiểm tay) chỉ với 1 lời gọi / 1,79 s và 0 USD phí index, còn agentic nâng lên 90% với ~2,4 lời gọi/câu."*

Ngược lại, wiki và graph tốn chi phí index trước (0,41 và 1,69 USD), tốn token hơn trên từng câu hỏi nên không có điểm hoà vốn, lại làm giảm accuracy ở câu tra cứu API chi tiết (wiki chỉ đạt 46% `single_hop`). Giá trị thực tế nhất của bước compile wiki là chạy định kỳ như một công cụ **lint tài liệu** để bắt mâu thuẫn nội bộ (như lỗi PDFKit ở q11) cho đội kỹ thuật sửa ngay từ nguồn. Cuối cùng, hệ thống production nên chặn sinh câu trả lời khi agentic trả về `sufficient=False` để khắc phục triệt để lỗi bịa đặt ở các câu ngoài phạm vi như q25.
