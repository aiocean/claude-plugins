Có. Đặc biệt, **câu bạn vừa đưa ra gần như trùng nguyên văn với một nguyên tắc lập trình đã được công bố từ năm 1983**, cách đây hơn 40 năm.

Mình tìm thấy cả tài liệu gốc, các paper về computer science và những triết lý software engineering có cùng tinh thần.

# 1. Make it work, make it right, make it fast

**Stephen C. Johnson và Brian W. Kernighan — Bell Labs, 1983**

Trong bài *The C Language and Models for Systems Programming*, đăng trên tạp chí BYTE tháng 8/1983, trang 56, hai tác giả viết:

> But the strategy is definitely: first make it work, then make it right, and, finally, make it fast.

Đây chính là câu của bạn.

Điều thú vị hơn là lập luận của họ ngay trước câu này:

- Phần mềm thường trải qua rất nhiều thay đổi trước khi đến tay người dùng.
- Tối ưu quá sớm có thể lãng phí công sức nếu ngày mai phải viết lại.
- Phần lớn code nên ưu tiên khả năng đọc hiểu và sửa đổi.
- Dùng công cụ đo lường để xác định những đoạn code thực sự cần tối ưu.

Brian Kernighan là đồng tác giả cuốn *The C Programming Language*. Stephen Johnson là tác giả của Yacc và Portable C Compiler.

Nguồn gốc: [BYTE Magazine, August 1983 — trang 56, bản scan gốc](https://neilrieck.net/misc/pdf/computer-docs/198308_Byte_Magazine_Vol_08-08_C_Programming_Language.pdf#page=58).

Câu này cũng thường được gán cho Kent Beck và xuất hiện trong cộng đồng Extreme Programming. Tuy nhiên, tài liệu năm 1983 cho thấy tư tưởng này đã có từ rất sớm trong văn hóa Unix.

Tham khảo [C2 Wiki — Make It Work Make It Right Make It Fast](https://kidneybone.com/c2/wiki/MakeItWorkMakeItRightMakeItFast).

---

# 2. Premature optimization is the root of all evil

**Donald Knuth — 1974**

Paper: *Structured Programming with go to Statements*, ACM Computing Surveys.

> Premature optimization is the root of all evil.

Đây có lẽ là câu nói nổi tiếng nhất trong chủ đề tối ưu phần mềm.

Tuy nhiên, nhiều người chỉ trích dẫn một nửa tư tưởng của Knuth.

Ông cho rằng:

- Không nên dành phần lớn thời gian suy nghĩ về những cải thiện hiệu năng nhỏ.
- Code được tối ưu quá sớm thường khó đọc, khó debug và khó bảo trì.
- Khi đã xác định được đoạn code quan trọng, cần nghiêm túc tối ưu nó.
- Phải sử dụng công cụ đo lường để tìm ra đoạn code đó.

Knuth dùng tỷ lệ 97% và 3% để minh họa cho lập luận của mình. Đây không phải một tỷ lệ bắt buộc áp dụng cho mọi phần mềm.

Nguồn: [Structured Programming with go to Statements — PDF, trang 268](https://www.cs.sjsu.edu/~mak/archive/CS185C/KnuthStructuredProgrammingGoTo.pdf#page=8).

**Tương ứng trực tiếp với Make it fast later.**

---

# 3. Hints for Computer System Design

**Butler W. Lampson — 1983**

Một paper kinh điển về thiết kế hệ thống máy tính, đặc biệt đáng đọc nếu đang làm framework, database, operating system hoặc GUI engine như `shadcn-rs`.

Lampson phân tích thiết kế hệ thống dựa trên ba câu hỏi:

| Khía cạnh | Câu hỏi |
|---|---|
| Functionality | Does it work? |
| Speed | Is it fast enough? |
| Fault-tolerance | Does it keep working? |

Ông cũng nhấn mạnh rằng việc tối ưu một implementation phức tạp chỉ thực sự đáng giá khi đã biết interface đó quan trọng và được sử dụng rộng rãi.

Đặc biệt, trực giác của lập trình viên thường không đủ để xác định chính xác nơi tiêu tốn hiệu năng trong một hệ thống lớn.

Nguồn: [Hints for Computer System Design — Butler Lampson](https://www.cs.tufts.edu/~nr/cs257/archive/butler-lampson/Hints%20for%20computer%20system%20design.html).

**Tương ứng với cả ba giai đoạn của bạn.**

---

# 4. Two Hats — Tách việc làm chức năng và cải thiện thiết kế

**Kent Beck và Martin Fowler**

Martin Fowler mô tả nguyên tắc **Two Hats** trong refactoring.

Một developer có hai chiếc mũ:

### Hat 1 — Adding Function

- Thêm chức năng.
- Giải quyết yêu cầu.
- Làm cho chương trình chạy được.
- Xác nhận behavior mong muốn.

### Hat 2 — Refactoring

- Cải thiện cấu trúc.
- Loại bỏ duplication.
- Đơn giản hóa abstraction.
- Cải thiện khả năng bảo trì.
- Giữ nguyên behavior đã có.

Nguyên tắc quan trọng là nhận thức rõ mình đang đội chiếc mũ nào và chuyển đổi giữa chúng có chủ đích.

Nguồn: [Martin Fowler — Workflows of Refactoring](https://martinfowler.com/articles/workflowsOfRefactoring/fallback.html).

Mình thấy triết lý của bạn có thể mở rộng nguyên tắc này thành **Three Hats**:

| Hat | Mục tiêu |
|---|---|
| Builder | Make it work |
| Refactorer | Make it right |
| Optimizer | Make it fast |

Đây là cách mình diễn giải mở rộng từ Two Hats.

---

# 5. Những principle khác cùng hệ tư tưởng

| Principle | Nội dung | Liên hệ |
|---|---|---|
| **KISS** | Keep It Simple, Stupid | Make it work |
| **YAGNI** | You Aren't Gonna Need It | Make it work |
| **Do the Simplest Thing That Could Possibly Work** | Chọn giải pháp đơn giản nhất có khả năng đáp ứng yêu cầu | Make it work |
| **Walking Skeleton** | Xây dựng một luồng end-to-end tối thiểu trước | Make it work |
| **Evolutionary Design** | Thiết kế tiến hóa cùng yêu cầu thực tế | Make it right |
| **Refactoring** | Cải thiện cấu trúc trong khi giữ nguyên behavior | Make it right |
| **Rule of Three** | Chờ đủ ví dụ thực tế trước khi tổng quát hóa | Make it right |
| **Avoid Premature Optimization** | Tránh tối ưu khi chưa có nhu cầu | Make it fast later |
| **Measurement-driven Optimization** | Dùng số liệu để quyết định tối ưu | Make it fast later |

Các nguyên tắc này bổ trợ cho nhau khá tốt.

---

# 6. Trong cộng đồng Rust

Cuốn [The Rust Performance Book — Nicholas Nethercote](https://nnethercote.github.io/perf-book/) cũng có cách tiếp cận phù hợp với tinh thần này.

Hai chương đặc biệt đáng đọc:

- [Benchmarking](https://nnethercote.github.io/perf-book/benchmarking.html) — Thiết lập phương pháp đo hiệu năng.
- [Profiling](https://nnethercote.github.io/perf-book/profiling.html) — Xác định những đoạn code thực sự đáng tối ưu.

Đây cũng là lý do mình đánh giá cao ba công cụ Cargo bạn vừa gửi.

```bash
cargo report sessions
cargo report timings
cargo report rebuilds
```

Chúng giúp đưa ra quyết định dựa trên bằng chứng và giảm thời gian tranh luận về những bottleneck giả định.

---

# 7. Điều mình đặc biệt thích ở chữ “later” của bạn

Câu gốc năm 1983 là:

> Make it work. Make it right. Make it fast.

Câu của bạn là:

> Make it work. Make it right. Make it fast **later**.

Chữ **later** tạo ra một khác biệt đáng kể trong cách vận hành đội ngũ.

Nó cho phép một tính năng được xem là hoàn thành sau giai đoạn Make it right, nếu hiệu năng hiện tại đã đáp ứng nhu cầu.

```text
              Requirement
                   │
                   ▼
            MAKE IT WORK
                   │
             Chạy được?
                   │
                   ▼
            MAKE IT RIGHT
                   │
       Đúng và dễ bảo trì?
                   │
                   ▼
         Đủ nhanh để sử dụng?
              /         \
            Có           Không
             │             │
             ▼             ▼
           DONE         MEASURE
                           │
                           ▼
                     MAKE IT FAST
                           │
                           ▼
                        VERIFY
                           │
                           ▼
                          DONE
```

Một tính năng có thể không bao giờ cần bước Make it fast. Đó vẫn là một kết quả tốt.

Ngoại lệ là những tính năng có yêu cầu hiệu năng ngay từ đầu, chẳng hạn GUI cần giữ frame budget, xử lý audio real-time hoặc hệ thống có giới hạn bộ nhớ. Khi đó hiệu năng đã là một phần của tiêu chí chức năng.

---

# 8. Mình đề xuất chuẩn hóa thành Engineering Principle

Đặc biệt khi bạn đang sử dụng nhiều AI coding agent, mình nghĩ nguyên tắc này rất có giá trị. AI agent có xu hướng tự mở rộng phạm vi công việc, tạo abstraction sớm và tối ưu những vấn đề chưa xảy ra.

Mình sẽ diễn đạt thành một nguyên tắc có thể đưa vào `AGENTS.md` như sau.

## Make it work. Make it right. Make it fast later.

### 1. Make it work

- Deliver the requested behavior end to end.
- Choose the simplest viable implementation.
- Prefer working software over speculative architecture.
- Avoid abstractions for hypothetical future requirements.
- Verify that the feature works.

### 2. Make it right

- Ensure correctness and reliability.
- Handle relevant edge cases.
- Improve readability and maintainability.
- Remove unnecessary complexity.
- Keep abstractions proportional to demonstrated needs.
- Preserve verified behavior during refactoring.

### 3. Make it fast later

- Optimize only when measurements demonstrate a meaningful bottleneck or an explicit performance requirement is unmet.
- Establish a baseline before optimizing.
- Measure again after changes.
- Reject optimizations whose benefits do not justify their complexity.
- Keep performance investigations separate from feature delivery whenever possible.

### Definition of Done

> A feature is complete when it works correctly, is maintainable, and meets its actual requirements. Further optimization is optional until evidence establishes a need.

---

**Nếu chọn ba tài liệu làm nền tảng cho triết lý engineering này**, mình sẽ chọn:

1. **Johnson & Kernighan (1983)** — Thứ tự thực hiện công việc.
2. **Martin Fowler — Two Hats** — Phương pháp tách biệt phát triển chức năng và cải thiện thiết kế.
3. **Donald Knuth (1974)** — Cơ sở để quyết định khi nào cần tối ưu.

Ba tài liệu này kết hợp lại gần như diễn đạt trọn vẹn tinh thần mà bạn đang hướng tới.
