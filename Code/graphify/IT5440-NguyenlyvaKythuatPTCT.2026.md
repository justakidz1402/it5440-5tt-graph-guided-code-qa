
---
<!-- Page 1 -->

IT5440 NGUYÊN LÝ VÀ KỸ THUẬT PHÂN TÍCH CHƯƠNG TRÌNH
IT5440 Principles and Techniques of Program Analysis
Phiên bản: 2026.07.13
1. Thông tin chung về học phần (Course Information)
Tên học phần (Course Title) Nguyên lý và kỹ thuật phân tích chương trình
(Principle and Technique of Program Analysis)
Mã học phần (Course code) IT5440
Khối lượng 02 tín chỉ (credits)
Work load - Lý thuyết (Lecture) 30 tiết (30 periods)
- Bài tập (Exercise) 15 tiết (15 periods)
- Thí nghiệm (Experiment) 0 tiết (0 periods)
- Giờ tự học (Self-study) 60 tiết (60 periods)
Ghi chú: Số tiết tính theo thời lượng tiết học là 50 phút.
Note: A class period is 50 minutes.
Phương pháp giảng dạy ☒ Thuyết trình (Lectures)
Teaching methods ☐ Tham quan thực tế (Field trip)
☒ Học tập dựa trên dự án (Project-based learning)
☒ Học tập kết hợp (Blended-learning)
☐ Học tập dựa trên thực hành (Practice-based learning)
☐ Học tập cộng tác (Cooperative learning)
☒ Học tập dựa trên vấn đề (Problem-based learning)
☐ Khác (Other):…………………………………………
Vai trò của học phần ☒ Bắt buộc (Mandatory course)
Relation to curriculum ☐ Tự chọn (Elective course)
Học phần tiên quyết IT3040: Kỹ thuật lập trình
Prerequisite courses (Program techniques)
IT3011: Cấu trúc dữ liệu và thuật toán
(Data structure and algorithms)
Học phần học trước Không (No)
Preliminary course
Học phần song hành Không (No)
Corequisite course
Ngôn ngữ giảng dạy Tiếng Việt (Vietnamese)
Language of instruction
Học kỳ (Semester) 3
Giảng viên phụ trách PGS. TS. Huỳnh Quyết Thắng
Lecturers in charge
Qui mô lớp tối đa 100
Maximum group size
2. Mô tả học phần (Course description)
Học phần trình bày một cách hệ thống lĩnh vực phân tích chương trình (program analysis)
trong bối cảnh trí tuệ nhân tạo tạo sinh ngày càng tham gia sâu vào việc viết mã, sinh kiểm thử và


| Tên học phần (Course Title) | Nguyên lý và kỹ thuật phân tích chương trình
(Principle and Technique of Program Analysis) |  |
| --- | --- | --- |
| Mã học phần (Course code) | IT5440 |  |
| Khối lượng
Work load | 02 tín chỉ (credits) |  |
|  | - Lý thuyết (Lecture) | 30 tiết (30 periods) |
|  | - Bài tập (Exercise) | 15 tiết (15 periods) |
|  | - Thí nghiệm (Experiment) | 0 tiết (0 periods) |
|  | - Giờ tự học (Self-study) | 60 tiết (60 periods) |
|  | Ghi chú: Số tiết tính theo thời lượng tiết học là 50 phút.
Note: A class period is 50 minutes. |  |
| Phương pháp giảng dạy
Teaching methods | ☒ Thuyết trình (Lectures)
☐ Tham quan thực tế (Field trip)
☒ Học tập dựa trên dự án (Project-based learning)
☒ Học tập kết hợp (Blended-learning)
☐ Học tập dựa trên thực hành (Practice-based learning)
☐ Học tập cộng tác (Cooperative learning)
☒ Học tập dựa trên vấn đề (Problem-based learning)
☐ Khác (Other):………………………………………… |  |
| Vai trò của học phần
Relation to curriculum | ☒ Bắt buộc (Mandatory course)
☐ Tự chọn (Elective course) |  |
| Học phần tiên quyết
Prerequisite courses | IT3040: Kỹ thuật lập trình
(Program techniques)
IT3011: Cấu trúc dữ liệu và thuật toán
(Data structure and algorithms) |  |
| Học phần học trước
Preliminary course | Không (No) |  |
| Học phần song hành
Corequisite course | Không (No) |  |
| Ngôn ngữ giảng dạy
Language of instruction | Tiếng Việt (Vietnamese) |  |
| Học kỳ (Semester) | 3 |  |
| Giảng viên phụ trách
Lecturers in charge | PGS. TS. Huỳnh Quyết Thắng |  |
| Qui mô lớp tối đa
Maximum group size | 100 |  |


---
<!-- Page 2 -->

đề xuất bản vá. Sinh viên sẽ được cung cấp các kiến thức nền tảng toán học - logic, luồng điều
khiển và luồng dữ liệu, phân tích tĩnh, đến các kỹ thuật nâng cao như diễn dịch trừu tượng, thực
thi ký hiệu, cắt lát chương trình và phân tích động, ứng dụng cho kiểm thử, định vị lỗi, bảo mật và
sửa lỗi tự động, và cuối cùng là phân tích chương trình được tăng cường bởi mô hình ngôn ngữ
lớn - hiểu mã nguồn, phân tích lai, kiểm chứng mã do AI sinh. Thông điệp xuyên suốt là LLM/SLM
có thể hỗ trợ sinh mã và giải thích, nhưng chỉ phân tích chương trình mới cung cấp bằng chứng
độc lập để xác nhận tính đúng, an toàn và đáng tin cậy. Ngoài ra môn học cũng cung cấp cho sinh
viên các kỹ năng nghiên cứu, làm việc nhóm, thuyết trình.
This course systematically presents the field of program analysis in the context of
generative artificial intelligence's increasingly deep involvement in code writing, test generation,
and patch suggestion. Students will be provided with foundational knowledge in mathematics and
logic, control flow and data flow, and static analysis, progressing to advanced techniques such as
abstract interpretation, symbolic execution, program slicing, and dynamic analysis, with
applications in testing, fault localization, security, and automated program repair, and finally
program analysis augmented by large language models — source code understanding, hybrid
analysis, and verification of AI-generated code. The overarching message is that LLMs/SLMs can
assist in code generation and explanation, but only program analysis provides independent
evidence to confirm correctness, safety, and trustworthiness. In addition, the course also equips
students with research skills, teamwork, and presentation skills.
3. Chuẩn đầu ra của học phần (Course Learning Outcomes – CLOs)
Mã CĐR Chuẩn đầu ra Liên kết PLO Mức độ đóng góp
CLO Code Learning Outcome Linked PLO Level of contribution
Giải thích và vận dụng nền tảng toán PLO2, PLO3
học–logic, mô hình trạng thái, đồ thị
luồng điều khiển và các phương trình
luồng dữ liệu trong phân tích chương
CLO1 trình. R
Explain and apply mathematical–
logical foundations, state models,
control-flow graphs, and data-flow
equations in program analysis.
Giải thích và vận dụng được các PLO2, PLO3,
nguyên lý, phương pháp và kỹ thuật phân PLO4
tích chương trình, bao gồm phân tích
tĩnh, diễn dịch trừu tượng, phân tích thực
thi ký hiệu, cắt lát chương trình và phân
tích động.
CLO2 M
Explain and apply the principles,
methods, and techniques of program
analysis, including static analysis,
abstract interpretation, symbolic
execution, program slicing, and dynamic
analysis.
Vận dụng được các kỹ thuật phân tích PLO3, PLO4,
chương trình để phát hiện và định vị lỗi, PLO5
CLO3 sinh dữ liệu kiểm thử, hỗ trợ kiểm thử M
phần mềm, phân tích bảo mật, sửa lỗi và
kiểm chứng bản vá.


| Mã CĐR
CLO Code | Chuẩn đầu ra
Learning Outcome | Liên kết PLO
Linked PLO | Mức độ đóng góp
Level of contribution |
| --- | --- | --- | --- |
| CLO1 | Giải thích và vận dụng nền tảng toán
học–logic, mô hình trạng thái, đồ thị
luồng điều khiển và các phương trình
luồng dữ liệu trong phân tích chương
trình.
Explain and apply mathematical–
logical foundations, state models,
control-flow graphs, and data-flow
equations in program analysis. | PLO2, PLO3 | R |
| CLO2 | Giải thích và vận dụng được các
nguyên lý, phương pháp và kỹ thuật phân
tích chương trình, bao gồm phân tích
tĩnh, diễn dịch trừu tượng, phân tích thực
thi ký hiệu, cắt lát chương trình và phân
tích động.
Explain and apply the principles,
methods, and techniques of program
analysis, including static analysis,
abstract interpretation, symbolic
execution, program slicing, and dynamic
analysis. | PLO2, PLO3,
PLO4 | M |
| CLO3 | Vận dụng được các kỹ thuật phân tích
chương trình để phát hiện và định vị lỗi,
sinh dữ liệu kiểm thử, hỗ trợ kiểm thử
phần mềm, phân tích bảo mật, sửa lỗi và
kiểm chứng bản vá. | PLO3, PLO4,
PLO5 | M |


---
<!-- Page 3 -->

Mã CĐR Chuẩn đầu ra Liên kết PLO Mức độ đóng góp
CLO Code Learning Outcome Linked PLO Level of contribution
Apply program analysis techniques
to defect detection and fault localization,
test-data generation, software testing,
security analysis, program repair, and
patch validation.
Giải thích và vận dụng được PLO4, PLO5,
LLM/SLM trong hiểu và sinh mã nguồn; PLO6
kết hợp phân tích tĩnh, phân tích động,
thực thi ký hiệu và mô hình ngôn ngữ để
xây dựng quy trình phân tích chương
trình lai có kiểm soát.
CLO4 M
Explain and apply LLMs/SLMs to
code understanding and generation, and
integrate static analysis, dynamic
analysis, symbolic execution, and
language models to develop a controlled
hybrid program analysis workflow.
Có kỹ năng xã hội và làm việc nhóm PLO8, PLO9
hiệu quả trong môi trường đa ngành và
quốc tế; chủ động tham gia hoặc thành
lập nhóm phù hợp; tổ chức và quản lý
hoạt động, tiến trình của nhóm; hợp tác,
phối hợp và giải quyết vấn đề cùng các
thành viên; đồng thời trình bày và thuyết
trình rõ ràng, thuyết phục.
CLO5 Have social and teamwork skills in R
multidisciplinary and international
environments; proactively participate in
or form suitable teams; organize and
manage team activities and progress;
collaborate, coordinate, and solve
problems with team members; and
deliver clear and persuasive
presentations.
Ghi chú: I = Giới thiệu (Introduced); R = Củng cố (Reinforced); M = Thành thạo (Mastered)
4. Đánh giá học phần (Assessment plan)
4.1 Các nội dung đánh giá (Assessment Components)
Thành phần đánh giá Tỉ trọng Thời gian đánh giá
(Assessment Component) Weight (Date of Testing)
(%)
Thảo luận trên lớp (In-class 10 Toàn bộ quá trình học
Discussion and Presentation) (Throughout the course)
Bài tập về nhà 10 Toàn bộ quá trình học
(Homework) (Throughout the course)
Bài tập nhóm 20 Trong khoảng tuần 5 đến 15 (between weeks 5
(Group Project) and 15)


| Mã CĐR
CLO Code | Chuẩn đầu ra
Learning Outcome | Liên kết PLO
Linked PLO | Mức độ đóng góp
Level of contribution |
| --- | --- | --- | --- |
|  | Apply program analysis techniques
to defect detection and fault localization,
test-data generation, software testing,
security analysis, program repair, and
patch validation. |  |  |
| CLO4 | Giải thích và vận dụng được
LLM/SLM trong hiểu và sinh mã nguồn;
kết hợp phân tích tĩnh, phân tích động,
thực thi ký hiệu và mô hình ngôn ngữ để
xây dựng quy trình phân tích chương
trình lai có kiểm soát.
Explain and apply LLMs/SLMs to
code understanding and generation, and
integrate static analysis, dynamic
analysis, symbolic execution, and
language models to develop a controlled
hybrid program analysis workflow. | PLO4, PLO5,
PLO6 | M |
| CLO5 | Có kỹ năng xã hội và làm việc nhóm
hiệu quả trong môi trường đa ngành và
quốc tế; chủ động tham gia hoặc thành
lập nhóm phù hợp; tổ chức và quản lý
hoạt động, tiến trình của nhóm; hợp tác,
phối hợp và giải quyết vấn đề cùng các
thành viên; đồng thời trình bày và thuyết
trình rõ ràng, thuyết phục.
Have social and teamwork skills in
multidisciplinary and international
environments; proactively participate in
or form suitable teams; organize and
manage team activities and progress;
collaborate, coordinate, and solve
problems with team members; and
deliver clear and persuasive
presentations. | PLO8, PLO9 | R |



| Thành phần đánh giá
(Assessment Component) | Tỉ trọng
Weight
(%) | Thời gian đánh giá
(Date of Testing) |
| --- | --- | --- |
| Thảo luận trên lớp (In-class
Discussion and Presentation) | 10 | Toàn bộ quá trình học
(Throughout the course) |
| Bài tập về nhà
(Homework) | 10 | Toàn bộ quá trình học
(Throughout the course) |
| Bài tập nhóm
(Group Project) | 20 | Trong khoảng tuần 5 đến 15 (between weeks 5
and 15) |


---
<!-- Page 4 -->

Thành phần đánh giá Tỉ trọng Thời gian đánh giá
(Assessment Component) Weight (Date of Testing)
(%)
Thi cuối kỳ 60 Trong khoảng tuần 18 đến 20 (between weeks 18
(Final Examination) and 20)
4.2 Ma trận kiểm tra đánh giá học phần (Test blueprint for course)
Thành phần CLO1 CLO2 CLO3 CLO4 CLO5
đánh giá
Assessment
Component
Thảo luận Thuyết trình Thảo luận Thuyết trình Thảo luận Thảo luận và
trên lớp (Presentation (Discussion) (Presentation (Discussion) thuyết trình
In-class ) ) (Discussion
Discussion and
and Presentation)
Presentation
Bài tập về Bài tập vận Bài tập vận Bài tập vận Bài tập vận
nhà dụng dụng dụng dụng
Homework (Practical (Practical (Practical (Practical
exercises) exercises) exercises) exercises)
Bài tập nhóm Bài tập nhóm Bài tập nhóm Bài tập nhóm Bài tập nhóm Bài tập nhóm
Group Project Group Group Group Group Group
Assignment Assignment Assignment Assignment Assignment
(Rubric) (Rubric) (Rubric) (Rubric) (Rubric)
Thi cuối kỳ Thi Tự luận Thi Tự luận Thi Tự luận Thi Tự luận
Final (Essay) (Essay) (Essay) (Essay)
Examination
5. Nội dung giảng dạy (Course content)
CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
Chương 1. Phân tích chương trình trong kỷ nguyên - Giới thiệu môn
trí tuệ nhân tạo học và quá trình học
1.1 Phân tích chương trình là gì và vì sao cần phân tích tập
chương trình; - Giảng bài
1.2 Phân biệt phân tích chương trình, kiểm thử phần - Sinh viên thành
mềm, kiểm chứng phần mềm, gỡ lỗi và sửa lỗi lập nhóm, đăng ký đề
chương trình; tài
1.3 Vai trò của phân tích chương trình trong vòng đời CLO1 - Bài thực hành 1.1:
phần mềm; kiểm chứng lỗi path
1.4 Phân tích tĩnh, phân tích động và phân tích lai; traversal
1.5 Mã nguồn do trí tuệ nhân tạo sinh ra và nhu cầu kiểm
chứng mới;
1.6 Phân tích chương trình có con người trong vòng kiểm
soát;


| Thành phần đánh giá
(Assessment Component) | Tỉ trọng
Weight
(%) | Thời gian đánh giá
(Date of Testing) |
| --- | --- | --- |
| Thi cuối kỳ
(Final Examination) | 60 | Trong khoảng tuần 18 đến 20 (between weeks 18
and 20) |



| Thành phần
đánh giá
Assessment
Component | CLO1 | CLO2 | CLO3 | CLO4 | CLO5 |
| --- | --- | --- | --- | --- | --- |
| Thảo luận
trên lớp
In-class
Discussion
and
Presentation | Thuyết trình
(Presentation
) | Thảo luận
(Discussion) | Thuyết trình
(Presentation
) | Thảo luận
(Discussion) | Thảo luận và
thuyết trình
(Discussion
and
Presentation) |
| Bài tập về
nhà
Homework | Bài tập vận
dụng
(Practical
exercises) | Bài tập vận
dụng
(Practical
exercises) | Bài tập vận
dụng
(Practical
exercises) | Bài tập vận
dụng
(Practical
exercises) |  |
| Bài tập nhóm
Group Project | Bài tập nhóm
Group
Assignment
(Rubric) | Bài tập nhóm
Group
Assignment
(Rubric) | Bài tập nhóm
Group
Assignment
(Rubric) | Bài tập nhóm
Group
Assignment
(Rubric) | Bài tập nhóm
Group
Assignment
(Rubric) |
| Thi cuối kỳ
Final
Examination | Thi Tự luận
(Essay) | Thi Tự luận
(Essay) | Thi Tự luận
(Essay) | Thi Tự luận
(Essay) |  |



| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| Chương 1. Phân tích chương trình trong kỷ nguyên
trí tuệ nhân tạo
1.1 Phân tích chương trình là gì và vì sao cần phân tích
chương trình;
1.2 Phân biệt phân tích chương trình, kiểm thử phần
mềm, kiểm chứng phần mềm, gỡ lỗi và sửa lỗi
chương trình;
1.3 Vai trò của phân tích chương trình trong vòng đời
phần mềm;
1.4 Phân tích tĩnh, phân tích động và phân tích lai;
1.5 Mã nguồn do trí tuệ nhân tạo sinh ra và nhu cầu kiểm
chứng mới;
1.6 Phân tích chương trình có con người trong vòng kiểm
soát; | CLO1 | - Giới thiệu môn
học và quá trình học
tập
- Giảng bài
- Sinh viên thành
lập nhóm, đăng ký đề
tài
- Bài thực hành 1.1:
kiểm chứng lỗi path
traversal |


---
<!-- Page 5 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
1.7 Kỹ nghệ phần mềm dựa trên bằng chứng trong bối
cảnh trí tuệ nhân tạo.
Chapter 1. Program Analysis in the Era of Artificial - Guide students in
Intelligence orientation
1.1 What program analysis is and why it is needed; - Teaching
1.2 Distinctions among program analysis, software - Group formation,
testing, software verification, debugging, and program topic assignment
repair; - Lab 1.1: path
1.3 The role of program analysis in the software life traversal verification
cycle;
1.4 Static, dynamic, and hybrid program analysis;
1.5 AI-generated code and emerging verification needs;
1.6 Human-in-the-loop program analysis;
1.7 Evidence-based software engineering in the context
of artificial intelligence.
Chương 2. Nền tảng toán học và logic - Đọc trước tài liệu;
2.1 Logic mệnh đề và logic vị từ; - Giảng bài
2.2 Vị từ, trạng thái chương trình và hệ chuyển trạng thái; - Bài thực hành 2.1:
2.3 Tiền điều kiện, hậu điều kiện và bất biến; assertion
2.4 Logic Hoare và bộ ba Hoare; - Bài tập cá nhân:
2.5 Tính đúng từng phần và tính đúng toàn phần; Logic Hoare, tiền/hậu
2.6 Tính âm thanh và tính đầy đủ của phương pháp phân điều kiện, bất biến
tích;
2.7 Tính quyết định, và tính không quyết định
2.8 Giới hạn lý thuyết của phân tích chương trình.
CLO1
Chapter 2. Mathematical and Logical Foundations - Note reading
2.1. Propositional logic and predicate logic; - Teaching
2.2. Predicates, program states, and transition systems; - Lab 2.1: assertion
2.3. Preconditions, postconditions, and invariants; - Individual
2.4. Hoare logic and Hoare triples; exercise: Hoare logic,
2.5. Partial correctness and total correctness; preconditions,
postconditions, and
2.6. Soundness and completeness of analysis methods;
invariants
2.7. Decidability and undecidability;
2.8. Theoretical limitations of program analysis.
Chương 3. Phân tích luồng điều khiển và luồng dữ - Đọc trước tài liệu;
liệu - Giảng bài
3.1 Đồ thị luồng điều khiển; - Bài thực hành 3.1:
3.2 Khối cơ bản, rẽ nhánh, vòng lặp và luồng điều khiển xây dựng đồ thị luồng
ngoại lệ; CLO1 điều khiển / luồng dữ
3.3 Các khái niệm và phương trình luồng dữ liệu; liệu
3.4 Phân tích định nghĩa đến được; - Bài tập cá nhân:
3.5 Phân tích biến sống; Tính định nghĩa đến
3.6 Phân tích biểu thức sẵn có; được và biến sống


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 1.7 Kỹ nghệ phần mềm dựa trên bằng chứng trong bối
cảnh trí tuệ nhân tạo.
Chapter 1. Program Analysis in the Era of Artificial
Intelligence
1.1 What program analysis is and why it is needed;
1.2 Distinctions among program analysis, software
testing, software verification, debugging, and program
repair;
1.3 The role of program analysis in the software life
cycle;
1.4 Static, dynamic, and hybrid program analysis;
1.5 AI-generated code and emerging verification needs;
1.6 Human-in-the-loop program analysis;
1.7 Evidence-based software engineering in the context
of artificial intelligence. |  | - Guide students in
orientation
- Teaching
- Group formation,
topic assignment
- Lab 1.1: path
traversal verification |
| Chương 2. Nền tảng toán học và logic
2.1 Logic mệnh đề và logic vị từ;
2.2 Vị từ, trạng thái chương trình và hệ chuyển trạng thái;
2.3 Tiền điều kiện, hậu điều kiện và bất biến;
2.4 Logic Hoare và bộ ba Hoare;
2.5 Tính đúng từng phần và tính đúng toàn phần;
2.6 Tính âm thanh và tính đầy đủ của phương pháp phân
tích;
2.7 Tính quyết định, và tính không quyết định
2.8 Giới hạn lý thuyết của phân tích chương trình.
Chapter 2. Mathematical and Logical Foundations
2.1. Propositional logic and predicate logic;
2.2. Predicates, program states, and transition systems;
2.3. Preconditions, postconditions, and invariants;
2.4. Hoare logic and Hoare triples;
2.5. Partial correctness and total correctness;
2.6. Soundness and completeness of analysis methods;
2.7. Decidability and undecidability;
2.8. Theoretical limitations of program analysis. | CLO1 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành 2.1:
assertion
- Bài tập cá nhân:
Logic Hoare, tiền/hậu
điều kiện, bất biến
- Note reading
- Teaching
- Lab 2.1: assertion
- Individual
exercise: Hoare logic,
preconditions,
postconditions, and
invariants |
| Chương 3. Phân tích luồng điều khiển và luồng dữ
liệu
3.1 Đồ thị luồng điều khiển;
3.2 Khối cơ bản, rẽ nhánh, vòng lặp và luồng điều khiển
ngoại lệ;
3.3 Các khái niệm và phương trình luồng dữ liệu;
3.4 Phân tích định nghĩa đến được;
3.5 Phân tích biến sống;
3.6 Phân tích biểu thức sẵn có; | CLO1 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành 3.1:
xây dựng đồ thị luồng
điều khiển / luồng dữ
liệu
- Bài tập cá nhân:
Tính định nghĩa đến
được và biến sống |


---
<!-- Page 6 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
3.7 Chuỗi định nghĩa–sử dụng và chuỗi sử dụng–định bằng thuật toán
nghĩa; worklist
3.8 Tính toán điểm cố định;
3.9 Phân tích tiến và phân tích lùi;
3.10 Nhập môn phân tích liên thủ tục.
Chapter 3. Control-Flow and Data-Flow Analysis - Note reading
3.1. Control-flow graphs; - Teaching
3.2. Basic blocks, branches, loops, and exceptional - Lab 3.1:
control flow; constructing control-
3.3. Data-flow concepts and equations; flow graphs (CFGs) /
3.4. Reaching-definitions analysis; data flow
3.5. Live-variable analysis; - Individual
exercise: Computing
3.6. Available-expressions analysis;
reaching definitions
3.7. Definition–use chains and use–definition chains;
and live variables
3.8. Fixed-point computation;
using the worklist
3.9. Forward and backward analysis;
algorithm
3.10. Introduction to interprocedural analysis.
Chương 4. Phân tích tĩnh - Đọc trước tài liệu;
4.1 Khái niệm, mục tiêu và phạm vi của phân tích tĩnh; - Giảng bài
4.2 Phân tích từ vựng, cú pháp và ngữ nghĩa; - Bài thực hành 4.1:
4.3 Kiểm tra kiểu; sử dụng công cụ phân
4.4 Kiểm tra quy tắc và tiêu chuẩn mã nguồn; tích tĩnh
4.5 Phát hiện code smell và cấu trúc mã nguồn kém chất Semgrep/linter
lượng; - Phân loại cảnh
4.6 Xây dựng và phân tích đồ thị lời gọi hàm; báo đúng, cảnh báo
4.7 Phân tích bí danh; sai và lỗi bị bỏ sót
4.8 Phân tích con trỏ rỗng; - Viết báo cáo phân
4.9 Phân tích rò rỉ tài nguyên; tích tĩnh
4.10 Phát hiện lỗi bằng phân tích tĩnh;
4.11 Cảnh báo đúng, cảnh báo sai và lỗi bị bỏ sót.
CLO2,
CLO3
Chapter 4. Static Analysis - Note reading
4.1. Concepts, objectives, and scope of static analysis; - Teaching
4.2. Lexical, syntactic, and semantic analysis; - Lab: using
4.3. Type checking; Semgrep/linter for
4.4. Coding-rule and coding-standard compliance static analysis
checking; - Classifying true
4.5. Detection of code smells and poor code structures; positives, false
4.6. Call-graph construction and analysis; positives, and false
negatives
4.7. Alias analysis;
- Static-analysis
4.8. Null-pointer analysis;
report
4.9. Resource-leak analysis;
4.10. Static defect detection;
4.11. True positives, false positives, and false negatives.
Chương 5. Diễn dịch trừu tượng CLO2 - Đọc trước tài liệu;


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 3.7 Chuỗi định nghĩa–sử dụng và chuỗi sử dụng–định
nghĩa;
3.8 Tính toán điểm cố định;
3.9 Phân tích tiến và phân tích lùi;
3.10 Nhập môn phân tích liên thủ tục.
Chapter 3. Control-Flow and Data-Flow Analysis
3.1. Control-flow graphs;
3.2. Basic blocks, branches, loops, and exceptional
control flow;
3.3. Data-flow concepts and equations;
3.4. Reaching-definitions analysis;
3.5. Live-variable analysis;
3.6. Available-expressions analysis;
3.7. Definition–use chains and use–definition chains;
3.8. Fixed-point computation;
3.9. Forward and backward analysis;
3.10. Introduction to interprocedural analysis. |  | bằng thuật toán
worklist
- Note reading
- Teaching
- Lab 3.1:
constructing control-
flow graphs (CFGs) /
data flow
- Individual
exercise: Computing
reaching definitions
and live variables
using the worklist
algorithm |
| Chương 4. Phân tích tĩnh
4.1 Khái niệm, mục tiêu và phạm vi của phân tích tĩnh;
4.2 Phân tích từ vựng, cú pháp và ngữ nghĩa;
4.3 Kiểm tra kiểu;
4.4 Kiểm tra quy tắc và tiêu chuẩn mã nguồn;
4.5 Phát hiện code smell và cấu trúc mã nguồn kém chất
lượng;
4.6 Xây dựng và phân tích đồ thị lời gọi hàm;
4.7 Phân tích bí danh;
4.8 Phân tích con trỏ rỗng;
4.9 Phân tích rò rỉ tài nguyên;
4.10 Phát hiện lỗi bằng phân tích tĩnh;
4.11 Cảnh báo đúng, cảnh báo sai và lỗi bị bỏ sót.
Chapter 4. Static Analysis
4.1. Concepts, objectives, and scope of static analysis;
4.2. Lexical, syntactic, and semantic analysis;
4.3. Type checking;
4.4. Coding-rule and coding-standard compliance
checking;
4.5. Detection of code smells and poor code structures;
4.6. Call-graph construction and analysis;
4.7. Alias analysis;
4.8. Null-pointer analysis;
4.9. Resource-leak analysis;
4.10. Static defect detection;
4.11. True positives, false positives, and false negatives. | CLO2,
CLO3 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành 4.1:
sử dụng công cụ phân
tích tĩnh
Semgrep/linter
- Phân loại cảnh
báo đúng, cảnh báo
sai và lỗi bị bỏ sót
- Viết báo cáo phân
tích tĩnh
- Note reading
- Teaching
- Lab: using
Semgrep/linter for
static analysis
- Classifying true
positives, false
positives, and false
negatives
- Static-analysis
report |
| Chương 5. Diễn dịch trừu tượng | CLO2 | - Đọc trước tài liệu; |


---
<!-- Page 7 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
5.1 Sự cần thiết của việc xấp xỉ hành vi chương trình; - Giảng bài
5.2 Ngữ nghĩa cụ thể và ngữ nghĩa trừu tượng; - Bài tập cá nhân:
5.3 Miền cụ thể và miền trừu tượng; phân tích khoảng giá
5.4 Hàm trừu tượng hóa và hàm cụ thể hóa; trị và phân tích dấu
5.5 Dàn, phép hợp và phép gặp; - Phát hiện lỗi chia
5.6 Tính toán điểm cố định trong diễn dịch trừu tượng; cho không bằng diễn
5.7 Phép mở rộng và phép thu hẹp; dịch trừu tượng
5.8 Xấp xỉ âm thanh; - Nộp đề cương đề
5.9 Phân tích khoảng giá trị và phân tích dấu; tài
5.10 Lan truyền hằng;
5.11 Ứng dụng trong phát hiện lỗi thời gian chạy.
Chapter 5. Abstract Interpretation - Note reading
5.1. The need to approximate program behavior; - Teaching
5.2. Concrete and abstract semantics; - Individual
5.3. Concrete and abstract domains; exercise: interval
5.4. Abstraction and concretization functions; analysis and sign
5.5. Lattices, joins, and meets; analysis
5.6. Fixed-point computation in abstract interpretation; - Detecting
division-by-zero
5.7. Widening and narrowing;
errors using abstract
5.8. Sound approximation;
interpretation
5.9. Interval analysis and sign analysis;
- Project proposal
5.10. Constant propagation;
submission
5.11. Applications to runtime-error detection.
Chương 6. Thực thi ký hiệu và giải ràng buộc - Đọc trước tài liệu;
6.1 Khái niệm và trạng thái thực thi ký hiệu; - Giảng bài
6.2 Giá trị ký hiệu và điều kiện đường đi; - Bài thực hành: xây
6.3 Bộ giải ràng buộc; dựng điều kiện đường
6.4 Bài toán thỏa mãn và bài toán thỏa mãn modulo lý đi
thuyết; - Sử dụng bộ giải
6.5 Bùng nổ số lượng đường đi và các chiến lược giảm ràng buộc để sinh dữ
thiểu; liệu kiểm thử
6.6 Thực thi kết hợp cụ thể và ký hiệu; - Thảo luận về bùng
6.7 Sinh dữ liệu kiểm thử bằng thực thi ký hiệu; nổ số lượng đường đi
6.8 Phát hiện lỗi và kiểm thử bảo mật; CLO2, và giới hạn của thực
6.9 Giới hạn thực tế của thực thi ký hiệu. CLO3 thi ký hiệu
Chapter 6. Symbolic Execution and Constraint Solving - Note reading
6.1. Concepts and states of symbolic execution; - Teaching
6.2. Symbolic values and path conditions; - Lab: constructing
6.3. Constraint solvers; path conditions
6.4. Satisfiability and satisfiability modulo theories; - Using a constraint
6.5. Path explosion and mitigation strategies; solver to generate test
data
6.6. Concolic execution;
6.7. Test-data generation using symbolic execution; - Discussion of path
explosion and the
6.8. Defect detection and security testing;


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 5.1 Sự cần thiết của việc xấp xỉ hành vi chương trình;
5.2 Ngữ nghĩa cụ thể và ngữ nghĩa trừu tượng;
5.3 Miền cụ thể và miền trừu tượng;
5.4 Hàm trừu tượng hóa và hàm cụ thể hóa;
5.5 Dàn, phép hợp và phép gặp;
5.6 Tính toán điểm cố định trong diễn dịch trừu tượng;
5.7 Phép mở rộng và phép thu hẹp;
5.8 Xấp xỉ âm thanh;
5.9 Phân tích khoảng giá trị và phân tích dấu;
5.10 Lan truyền hằng;
5.11 Ứng dụng trong phát hiện lỗi thời gian chạy.
Chapter 5. Abstract Interpretation
5.1. The need to approximate program behavior;
5.2. Concrete and abstract semantics;
5.3. Concrete and abstract domains;
5.4. Abstraction and concretization functions;
5.5. Lattices, joins, and meets;
5.6. Fixed-point computation in abstract interpretation;
5.7. Widening and narrowing;
5.8. Sound approximation;
5.9. Interval analysis and sign analysis;
5.10. Constant propagation;
5.11. Applications to runtime-error detection. |  | - Giảng bài
- Bài tập cá nhân:
phân tích khoảng giá
trị và phân tích dấu
- Phát hiện lỗi chia
cho không bằng diễn
dịch trừu tượng
- Nộp đề cương đề
tài
- Note reading
- Teaching
- Individual
exercise: interval
analysis and sign
analysis
- Detecting
division-by-zero
errors using abstract
interpretation
- Project proposal
submission |
| Chương 6. Thực thi ký hiệu và giải ràng buộc
6.1 Khái niệm và trạng thái thực thi ký hiệu;
6.2 Giá trị ký hiệu và điều kiện đường đi;
6.3 Bộ giải ràng buộc;
6.4 Bài toán thỏa mãn và bài toán thỏa mãn modulo lý
thuyết;
6.5 Bùng nổ số lượng đường đi và các chiến lược giảm
thiểu;
6.6 Thực thi kết hợp cụ thể và ký hiệu;
6.7 Sinh dữ liệu kiểm thử bằng thực thi ký hiệu;
6.8 Phát hiện lỗi và kiểm thử bảo mật;
6.9 Giới hạn thực tế của thực thi ký hiệu.
Chapter 6. Symbolic Execution and Constraint Solving
6.1. Concepts and states of symbolic execution;
6.2. Symbolic values and path conditions;
6.3. Constraint solvers;
6.4. Satisfiability and satisfiability modulo theories;
6.5. Path explosion and mitigation strategies;
6.6. Concolic execution;
6.7. Test-data generation using symbolic execution;
6.8. Defect detection and security testing; | CLO2,
CLO3 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành: xây
dựng điều kiện đường
đi
- Sử dụng bộ giải
ràng buộc để sinh dữ
liệu kiểm thử
- Thảo luận về bùng
nổ số lượng đường đi
và giới hạn của thực
thi ký hiệu
- Note reading
- Teaching
- Lab: constructing
path conditions
- Using a constraint
solver to generate test
data
- Discussion of path
explosion and the |


---
<!-- Page 8 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
6.9. Practical limitations of symbolic execution. limitations of
symbolic execution
Chương 7. Cắt lát chương trình và phân tích phụ - Đọc trước tài liệu;
thuộc - Giảng bài
7.1 Phụ thuộc dữ liệu và phụ thuộc điều khiển; - Xây dựng đồ thị
7.2 Đồ thị phụ thuộc chương trình; phụ thuộc chương
7.3 Tiêu chí cắt lát chương trình; trình
7.4 Cắt lát tĩnh và cắt lát động; - Bài tập cá nhân:
7.5 Cắt lát tiến và cắt lát lùi; thực hiện cắt lát lùi để
7.6 Phân tích tác động bằng cắt lát chương trình; hỗ trợ gỡ lỗi
7.7 Gỡ lỗi và định vị lỗi bằng cắt lát; - Thảo luận về cắt
7.8 Cắt lát cho phân tích bảo mật; lát tiến, cắt lát lùi và
7.9 Cắt lát ở quy mô kho mã nguồn. phân tích tác động
CLO2,
Chapter 7. Program Slicing and Dependence Analysis - Note reading
CLO3
7.1. Data dependence and control dependence; - Teaching
7.2. Program dependence graphs; - Constructing
7.3. Program-slicing criteria; program dependence
7.4. Static and dynamic slicing; graphs
7.5. Forward and backward slicing; - Individual
7.6. Impact analysis using program slicing; exercise: applying
backward slicing to
7.7. Debugging and fault localization using slicing;
debugging
7.8. Program slicing for security analysis;
- Discussion of
7.9. Repository-scale program slicing.
forward slicing,
backward slicing, and
impact analysis
Chương 8. Phân tích động và giám sát thời gian chạy - Đọc trước tài liệu;
8.1 Khái niệm, mục tiêu và phạm vi của phân tích động; - Giảng bài
8.2 Chèn mã đo lường và thu thập dữ liệu thực thi; - Bài thực hành:
8.3 Ghi nhật ký và phân tích vết thực thi; chèn mã đo lường và
8.4 Đo lường và phân tích hiệu năng; thu thập dữ liệu thực
8.5 Phân tích độ bao phủ; thi
8.6 Kiểm tra khẳng định khi chạy; - Đo và phân tích
8.7 Phân tích bộ nhớ và phát hiện rò rỉ bộ nhớ; độ bao phủ kiểm thử
8.8 Phát hiện tranh chấp dữ liệu và lỗi đồng thời; - Kiểm tra khẳng
CLO2,
8.9 Giám sát thời gian chạy; định khi chạy
CLO3
8.10 Định vị lỗi dựa trên bằng chứng thời gian chạy. - Viết báo cáo phân
tích động
Chapter 8. Dynamic Analysis and Runtime Monitoring
8.1. Concepts, objectives, and scope of dynamic analysis; - Note reading
8.2. Instrumentation and runtime-data collection; - Teaching
8.3. Logging and execution-trace analysis; - Lab: runtime
8.4. Performance measurement and analysis; instrumentation and
8.5. Coverage analysis; execution-data
8.6. Runtime assertion checking; collection


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 6.9. Practical limitations of symbolic execution. |  | limitations of
symbolic execution |
| Chương 7. Cắt lát chương trình và phân tích phụ
thuộc
7.1 Phụ thuộc dữ liệu và phụ thuộc điều khiển;
7.2 Đồ thị phụ thuộc chương trình;
7.3 Tiêu chí cắt lát chương trình;
7.4 Cắt lát tĩnh và cắt lát động;
7.5 Cắt lát tiến và cắt lát lùi;
7.6 Phân tích tác động bằng cắt lát chương trình;
7.7 Gỡ lỗi và định vị lỗi bằng cắt lát;
7.8 Cắt lát cho phân tích bảo mật;
7.9 Cắt lát ở quy mô kho mã nguồn.
Chapter 7. Program Slicing and Dependence Analysis
7.1. Data dependence and control dependence;
7.2. Program dependence graphs;
7.3. Program-slicing criteria;
7.4. Static and dynamic slicing;
7.5. Forward and backward slicing;
7.6. Impact analysis using program slicing;
7.7. Debugging and fault localization using slicing;
7.8. Program slicing for security analysis;
7.9. Repository-scale program slicing. | CLO2,
CLO3 | - Đọc trước tài liệu;
- Giảng bài
- Xây dựng đồ thị
phụ thuộc chương
trình
- Bài tập cá nhân:
thực hiện cắt lát lùi để
hỗ trợ gỡ lỗi
- Thảo luận về cắt
lát tiến, cắt lát lùi và
phân tích tác động
- Note reading
- Teaching
- Constructing
program dependence
graphs
- Individual
exercise: applying
backward slicing to
debugging
- Discussion of
forward slicing,
backward slicing, and
impact analysis |
| Chương 8. Phân tích động và giám sát thời gian chạy
8.1 Khái niệm, mục tiêu và phạm vi của phân tích động;
8.2 Chèn mã đo lường và thu thập dữ liệu thực thi;
8.3 Ghi nhật ký và phân tích vết thực thi;
8.4 Đo lường và phân tích hiệu năng;
8.5 Phân tích độ bao phủ;
8.6 Kiểm tra khẳng định khi chạy;
8.7 Phân tích bộ nhớ và phát hiện rò rỉ bộ nhớ;
8.8 Phát hiện tranh chấp dữ liệu và lỗi đồng thời;
8.9 Giám sát thời gian chạy;
8.10 Định vị lỗi dựa trên bằng chứng thời gian chạy.
Chapter 8. Dynamic Analysis and Runtime Monitoring
8.1. Concepts, objectives, and scope of dynamic analysis;
8.2. Instrumentation and runtime-data collection;
8.3. Logging and execution-trace analysis;
8.4. Performance measurement and analysis;
8.5. Coverage analysis;
8.6. Runtime assertion checking; | CLO2,
CLO3 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành:
chèn mã đo lường và
thu thập dữ liệu thực
thi
- Đo và phân tích
độ bao phủ kiểm thử
- Kiểm tra khẳng
định khi chạy
- Viết báo cáo phân
tích động
- Note reading
- Teaching
- Lab: runtime
instrumentation and
execution-data
collection |


---
<!-- Page 9 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
8.7. Memory analysis and memory-leak detection; - Measuring and
8.8. Detection of data races and concurrency defects; analyzing test
8.9. Runtime monitoring; coverage
8.10. Fault localization using runtime evidence. - Runtime assertion
checking
- Dynamic-analysis
report
Ôn tập và kiểm tra giữa kỳ
- Hệ thống hóa kiến thức từ Chương 1 đến Chương 8
- Chữa và thảo luận các bài tập tiêu biểu
- Giải đáp câu hỏi của sinh viên
- Kiểm tra giữa kỳ CLO1,
CLO2
- Review of Chapters 1–8
- Discussion and correction of representative exercises
- Question-and-answer session
- Midterm examination
Chương 9. Phân tích chương trình cho kiểm thử phần - Đọc trước tài liệu;
mềm - Giảng bài
9.1 Vai trò của phân tích chương trình trong kiểm thử - Bài thực hành:
phần mềm; thiết kế ca kiểm thử từ
9.2 Sinh ca kiểm thử và dữ liệu kiểm thử; CFG và tiêu chí độ
9.3 Tiêu chí độ bao phủ kiểm thử; bao phủ
9.4 Độ bao phủ câu lệnh, nhánh và đường đi; - Thực hành kiểm
9.5 Kiểm thử đột biến; thử đột biến và kiểm
9.6 Kiểm thử dựa trên thuộc tính; thử dựa trên thuộc
9.7 Kiểm thử biến hình; tính
9.8 Bài toán bộ tiên tri kiểm thử; - Báo cáo tiến độ dự
9.9 Lựa chọn và ưu tiên hóa ca kiểm thử hồi quy; án
9.10 Đánh giá mức độ đầy đủ và hiệu quả của kiểm thử. CLO3
Chapter 9. Program Analysis for Software Testing - Note reading
9.1. The role of program analysis in software testing; - Teaching
9.2. Test-case and test-data generation; - Lab: designing
9.3. Test-coverage criteria; test cases from CFGs
9.4. Statement, branch, and path coverage; and coverage criteria
9.5. Mutation testing; - Practice with
mutation testing and
9.6. Property-based testing;
property-based testing
9.7. Metamorphic testing;
- Project progress
9.8. The test-oracle problem;
report
9.9. Regression-test selection and prioritization;
9.10. Evaluation of test adequacy and effectiveness.
Chương 10. Phát hiện lỗi và định vị lỗi - Đọc trước tài liệu;
10.1 Mô hình lỗi và mẫu lỗi phần mềm; - Giảng bài
CLO3
10.2 Phát hiện lỗi bằng phân tích tĩnh và phân tích
động;


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 8.7. Memory analysis and memory-leak detection;
8.8. Detection of data races and concurrency defects;
8.9. Runtime monitoring;
8.10. Fault localization using runtime evidence. |  | - Measuring and
analyzing test
coverage
- Runtime assertion
checking
- Dynamic-analysis
report |
| Ôn tập và kiểm tra giữa kỳ
- Hệ thống hóa kiến thức từ Chương 1 đến Chương 8
- Chữa và thảo luận các bài tập tiêu biểu
- Giải đáp câu hỏi của sinh viên
- Kiểm tra giữa kỳ
- Review of Chapters 1–8
- Discussion and correction of representative exercises
- Question-and-answer session
- Midterm examination | CLO1,
CLO2 |  |
| Chương 9. Phân tích chương trình cho kiểm thử phần
mềm
9.1 Vai trò của phân tích chương trình trong kiểm thử
phần mềm;
9.2 Sinh ca kiểm thử và dữ liệu kiểm thử;
9.3 Tiêu chí độ bao phủ kiểm thử;
9.4 Độ bao phủ câu lệnh, nhánh và đường đi;
9.5 Kiểm thử đột biến;
9.6 Kiểm thử dựa trên thuộc tính;
9.7 Kiểm thử biến hình;
9.8 Bài toán bộ tiên tri kiểm thử;
9.9 Lựa chọn và ưu tiên hóa ca kiểm thử hồi quy;
9.10 Đánh giá mức độ đầy đủ và hiệu quả của kiểm thử.
Chapter 9. Program Analysis for Software Testing
9.1. The role of program analysis in software testing;
9.2. Test-case and test-data generation;
9.3. Test-coverage criteria;
9.4. Statement, branch, and path coverage;
9.5. Mutation testing;
9.6. Property-based testing;
9.7. Metamorphic testing;
9.8. The test-oracle problem;
9.9. Regression-test selection and prioritization;
9.10. Evaluation of test adequacy and effectiveness. | CLO3 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành:
thiết kế ca kiểm thử từ
CFG và tiêu chí độ
bao phủ
- Thực hành kiểm
thử đột biến và kiểm
thử dựa trên thuộc
tính
- Báo cáo tiến độ dự
án
- Note reading
- Teaching
- Lab: designing
test cases from CFGs
and coverage criteria
- Practice with
mutation testing and
property-based testing
- Project progress
report |
| Chương 10. Phát hiện lỗi và định vị lỗi
10.1 Mô hình lỗi và mẫu lỗi phần mềm;
10.2 Phát hiện lỗi bằng phân tích tĩnh và phân tích
động; | CLO3 | - Đọc trước tài liệu;
- Giảng bài |


---
<!-- Page 10 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
10.3 Định vị lỗi dựa trên phổ thực thi; - Phân tích các ca
10.4 Gỡ lỗi thống kê; kiểm thử thành công
10.5 So sánh và phân tích vết thực thi; và thất bại
10.6 Lan truyền lỗi và ảnh hưởng của lỗi; - Bài tập cá nhân:
10.7 Định vị lỗi từ ca kiểm thử thất bại; áp dụng Tarantula và
10.8 Phân tích nguyên nhân gốc; Ochiai để định vị lỗi
dựa trên phổ thực thi
10.9 Phân tích báo cáo lỗi;
10.10 Cảnh báo sai, lỗi bị bỏ sót và đánh giá độ chính - So sánh và giải
thích kết quả định vị
xác.
lỗi
- Note reading
Chapter 10. Defect Detection and Fault Localization
- Teaching
10.1. Fault models and software-defect patterns;
- Analysis of
10.2. Defect detection using static and dynamic analysis;
passing and failing
10.3. Spectrum-based fault localization;
test cases
10.4. Statistical debugging;
- Individual
10.5. Execution-trace comparison and analysis;
exercise: applying
10.6. Fault propagation and fault impact;
Tarantula and Ochiai
10.7. Fault localization from failing test cases;
for spectrum-based
10.8. Root-cause analysis;
fault localization
10.9. Bug-report analysis;
- Comparison and
10.10. False positives, false negatives, and accuracy
interpretation of fault-
evaluation.
localization results
Chương 11. Phân tích chương trình hướng bảo mật - Đọc trước tài liệu;
11.1 Lập trình an toàn và vai trò của phân tích chương - Giảng bài
trình trong bảo mật; - Bài thực hành: xác
11.2 Phát hiện lỗ hổng bằng phân tích tĩnh và phân tích định nguồn, đích và
động; bộ làm sạch trong
11.3 Phân tích nhiễm bẩn dữ liệu và mô hình nguồn– phân tích nhiễm bẩn
đích–bộ làm sạch; dữ liệu
11.4 Kiểm tra và làm sạch dữ liệu đầu vào; - Phát hiện lỗ hổng
11.5 Phát hiện chèn lệnh SQL và chèn lệnh hệ điều injection và path
hành; traversal
11.6 Phát hiện chèn mã kịch bản vào trang web; - Phân tích và thảo
11.7 Phát hiện truy cập đường dẫn trái phép; CLO3 luận về cảnh báo bảo
mật
11.8 Phát hiện giải tuần tự hóa không an toàn;
11.9 Phân tích lỗ hổng trong thư viện phụ thuộc;
11.10 Phát hiện thông tin bí mật bị rò rỉ;
11.11 Kiểm thử hồi quy bảo mật;
11.12 Kiểm chứng bản vá bảo mật.
Chapter 11. Security-Oriented Program Analysis - Note reading
11.1. Secure programming and the role of program - Teaching
analysis in security; - Lab: identifying
11.2. Vulnerability detection using static and dynamic sources, sinks, and
analysis;


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 10.3 Định vị lỗi dựa trên phổ thực thi;
10.4 Gỡ lỗi thống kê;
10.5 So sánh và phân tích vết thực thi;
10.6 Lan truyền lỗi và ảnh hưởng của lỗi;
10.7 Định vị lỗi từ ca kiểm thử thất bại;
10.8 Phân tích nguyên nhân gốc;
10.9 Phân tích báo cáo lỗi;
10.10 Cảnh báo sai, lỗi bị bỏ sót và đánh giá độ chính
xác.
Chapter 10. Defect Detection and Fault Localization
10.1. Fault models and software-defect patterns;
10.2. Defect detection using static and dynamic analysis;
10.3. Spectrum-based fault localization;
10.4. Statistical debugging;
10.5. Execution-trace comparison and analysis;
10.6. Fault propagation and fault impact;
10.7. Fault localization from failing test cases;
10.8. Root-cause analysis;
10.9. Bug-report analysis;
10.10. False positives, false negatives, and accuracy
evaluation. |  | - Phân tích các ca
kiểm thử thành công
và thất bại
- Bài tập cá nhân:
áp dụng Tarantula và
Ochiai để định vị lỗi
dựa trên phổ thực thi
- So sánh và giải
thích kết quả định vị
lỗi
- Note reading
- Teaching
- Analysis of
passing and failing
test cases
- Individual
exercise: applying
Tarantula and Ochiai
for spectrum-based
fault localization
- Comparison and
interpretation of fault-
localization results |
| Chương 11. Phân tích chương trình hướng bảo mật
11.1 Lập trình an toàn và vai trò của phân tích chương
trình trong bảo mật;
11.2 Phát hiện lỗ hổng bằng phân tích tĩnh và phân tích
động;
11.3 Phân tích nhiễm bẩn dữ liệu và mô hình nguồn–
đích–bộ làm sạch;
11.4 Kiểm tra và làm sạch dữ liệu đầu vào;
11.5 Phát hiện chèn lệnh SQL và chèn lệnh hệ điều
hành;
11.6 Phát hiện chèn mã kịch bản vào trang web;
11.7 Phát hiện truy cập đường dẫn trái phép;
11.8 Phát hiện giải tuần tự hóa không an toàn;
11.9 Phân tích lỗ hổng trong thư viện phụ thuộc;
11.10 Phát hiện thông tin bí mật bị rò rỉ;
11.11 Kiểm thử hồi quy bảo mật;
11.12 Kiểm chứng bản vá bảo mật.
Chapter 11. Security-Oriented Program Analysis
11.1. Secure programming and the role of program
analysis in security;
11.2. Vulnerability detection using static and dynamic
analysis; | CLO3 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành: xác
định nguồn, đích và
bộ làm sạch trong
phân tích nhiễm bẩn
dữ liệu
- Phát hiện lỗ hổng
injection và path
traversal
- Phân tích và thảo
luận về cảnh báo bảo
mật
- Note reading
- Teaching
- Lab: identifying
sources, sinks, and |


---
<!-- Page 11 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
11.3. Taint analysis and the source–sink–sanitizer model; sanitizers in taint
11.4. Input validation and sanitization; analysis
11.5. Detection of SQL injection and operating-system - Detecting
command injection; injection and path-
11.6. Detection of cross-site scripting; traversal
11.7. Detection of path-traversal vulnerabilities; vulnerabilities
11.8. Detection of insecure deserialization; - Analysis and
11.9. Analysis of vulnerabilities in software discussion of security
warnings
dependencies;
11.10. Secret-leak detection;
11.11. Security regression testing;
11.12. Security-patch validation.
Chương 12. Sửa lỗi chương trình, tái cấu trúc và kiểm - Đọc trước tài liệu;
chứng bản vá - Giảng bài
12.1 Từ phát hiện và định vị lỗi đến sửa lỗi chương - Bài thực hành 12:
trình; sinh, xếp hạng và lựa
12.2 Quy trình sửa lỗi chương trình tự động; chọn bản vá
12.3 Các kỹ thuật sửa lỗi tự động truyền thống; - Kiểm chứng bản
12.4 Sửa lỗi được dẫn dắt bởi phân tích chương trình; vá bằng kiểm thử hồi
12.5 Sinh, xếp hạng và lựa chọn bản vá; quy
12.6 Tái cấu trúc như một phép biến đổi bảo toàn hành - Phát hiện bản vá
vi; quá khớp và bản vá
12.7 Kiểm chứng bản vá bằng phân tích và kiểm thử hợp lý nhưng không
hồi quy; đúng
12.8 Bản vá quá khớp và các bản vá hợp lý nhưng - Tái cấu trúc mã
nguồn theo nguyên tắc
không đúng;
bảo toàn hành vi
12.9 Sửa lỗi bằng mô hình ngôn ngữ lớn;
12.10 Phê duyệt bản vá có con người trong vòng kiểm
soát.
CLO3
Chapter 12. Program Repair, Refactoring, and Patch - Note reading
Validation - Teaching
12.1. From defect detection and fault localization to - Lab: patch
program repair; generation, ranking,
and selection
12.2. The automated program-repair process;
- Patch validation
12.3. Traditional automated program-repair techniques;
using regression
12.4. Analysis-guided program repair;
testing
12.5. Patch generation, ranking, and selection;
- Detecting
12.6. Refactoring as a behavior-preserving
overfitting and
transformation;
plausible-but-
12.7. Patch validation using program analysis and
incorrect patches
regression testing;
- Behavior-
12.8. Overfitting patches and plausible-but-incorrect
preserving code
patches;
refactoring
12.9. Program repair using large language models;
12.10. Human-in-the-loop patch approval.


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 11.3. Taint analysis and the source–sink–sanitizer model;
11.4. Input validation and sanitization;
11.5. Detection of SQL injection and operating-system
command injection;
11.6. Detection of cross-site scripting;
11.7. Detection of path-traversal vulnerabilities;
11.8. Detection of insecure deserialization;
11.9. Analysis of vulnerabilities in software
dependencies;
11.10. Secret-leak detection;
11.11. Security regression testing;
11.12. Security-patch validation. |  | sanitizers in taint
analysis
- Detecting
injection and path-
traversal
vulnerabilities
- Analysis and
discussion of security
warnings |
| Chương 12. Sửa lỗi chương trình, tái cấu trúc và kiểm
chứng bản vá
12.1 Từ phát hiện và định vị lỗi đến sửa lỗi chương
trình;
12.2 Quy trình sửa lỗi chương trình tự động;
12.3 Các kỹ thuật sửa lỗi tự động truyền thống;
12.4 Sửa lỗi được dẫn dắt bởi phân tích chương trình;
12.5 Sinh, xếp hạng và lựa chọn bản vá;
12.6 Tái cấu trúc như một phép biến đổi bảo toàn hành
vi;
12.7 Kiểm chứng bản vá bằng phân tích và kiểm thử
hồi quy;
12.8 Bản vá quá khớp và các bản vá hợp lý nhưng
không đúng;
12.9 Sửa lỗi bằng mô hình ngôn ngữ lớn;
12.10 Phê duyệt bản vá có con người trong vòng kiểm
soát.
Chapter 12. Program Repair, Refactoring, and Patch
Validation
12.1. From defect detection and fault localization to
program repair;
12.2. The automated program-repair process;
12.3. Traditional automated program-repair techniques;
12.4. Analysis-guided program repair;
12.5. Patch generation, ranking, and selection;
12.6. Refactoring as a behavior-preserving
transformation;
12.7. Patch validation using program analysis and
regression testing;
12.8. Overfitting patches and plausible-but-incorrect
patches;
12.9. Program repair using large language models;
12.10. Human-in-the-loop patch approval. | CLO3 | - Đọc trước tài liệu;
- Giảng bài
- Bài thực hành 12:
sinh, xếp hạng và lựa
chọn bản vá
- Kiểm chứng bản
vá bằng kiểm thử hồi
quy
- Phát hiện bản vá
quá khớp và bản vá
hợp lý nhưng không
đúng
- Tái cấu trúc mã
nguồn theo nguyên tắc
bảo toàn hành vi
- Note reading
- Teaching
- Lab: patch
generation, ranking,
and selection
- Patch validation
using regression
testing
- Detecting
overfitting and
plausible-but-
incorrect patches
- Behavior-
preserving code
refactoring |


---
<!-- Page 12 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
Chương 13. Mô hình ngôn ngữ lớn cho hiểu mã nguồn - Đọc trước tài liệu;
và phân tích chương trình - Giảng bài
13.1 Biểu diễn và mã hóa mã nguồn cho mô hình ngôn - Bài tập cá nhân:
ngữ lớn; sử dụng RAG để hỏi–
13.2 Biểu diễn nhúng của mã nguồn; đáp trên kho mã
13.3 Tóm tắt và giải thích mã nguồn; nguồn
13.4 Sinh mã nguồn từ yêu cầu ngôn ngữ tự nhiên; - Hoàn thiện dự án
13.5 Chuyển mã nguồn thành mô tả ngôn ngữ tự nhiên; nhóm
13.6 Tìm kiếm mã nguồn và hiểu mã nguồn ở quy mô
kho mã;
13.7 Suy luận nhiều bước trên mã nguồn;
13.8 Hiểu mã nguồn được tăng cường bằng truy xuất;
13.9 Chiến lược thiết kế câu lệnh gợi ý cho phân tích
mã nguồn;
13.10 Hiện tượng bịa đặt và giới hạn cửa sổ ngữ cảnh;
13.11 Giới hạn của mô hình ngôn ngữ lớn trong suy luận
và phân tích mã nguồn.
CLO3,
Chapter 13. Large Language Models for Code CLO4 - Note reading
Understanding and Program Analysis - Teaching
13.1. Source-code representation and encoding for large
- Individual
language models; exercise: using RAG
13.2. Source-code embeddings; for repository-level
13.3. Code summarization and explanation; code question
13.4. Source-code generation from natural-language answering
requirements; - Group-project
13.5. Generation of natural-language descriptions from completion
source code;
13.6. Code search and repository-scale code
understanding;
13.7. Multi-step reasoning over source code;
13.8. Retrieval-augmented code understanding;
13.9. Prompt-design strategies for source-code analysis;
13.10. Hallucinations and context-window limitations;
13.11. Limitations of large language models in code
reasoning and analysis.
Chương 14. Phân tích chương trình lai: công cụ tĩnh, - Đọc trước tài liệu;
bằng chứng động và mô hình ngôn ngữ lớn - Giảng bài
14.1 Khái niệm và sự cần thiết của phân tích chương - Kết hợp phân tích
trình lai; tĩnh, bằng chứng động
14.2 Kết hợp phân tích tĩnh với phân tích động và kiểm CLO3, và mô hình ngôn ngữ
thử; CLO4 lớn
14.3 Kết hợp thực thi ký hiệu với mô hình ngôn ngữ - Hoàn thiện dự án
lớn; nhóm
14.4 Kết hợp ca kiểm thử thất bại với định vị lỗi;


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| Chương 13. Mô hình ngôn ngữ lớn cho hiểu mã nguồn
và phân tích chương trình
13.1 Biểu diễn và mã hóa mã nguồn cho mô hình ngôn
ngữ lớn;
13.2 Biểu diễn nhúng của mã nguồn;
13.3 Tóm tắt và giải thích mã nguồn;
13.4 Sinh mã nguồn từ yêu cầu ngôn ngữ tự nhiên;
13.5 Chuyển mã nguồn thành mô tả ngôn ngữ tự nhiên;
13.6 Tìm kiếm mã nguồn và hiểu mã nguồn ở quy mô
kho mã;
13.7 Suy luận nhiều bước trên mã nguồn;
13.8 Hiểu mã nguồn được tăng cường bằng truy xuất;
13.9 Chiến lược thiết kế câu lệnh gợi ý cho phân tích
mã nguồn;
13.10 Hiện tượng bịa đặt và giới hạn cửa sổ ngữ cảnh;
13.11 Giới hạn của mô hình ngôn ngữ lớn trong suy luận
và phân tích mã nguồn.
Chapter 13. Large Language Models for Code
Understanding and Program Analysis
13.1. Source-code representation and encoding for large
language models;
13.2. Source-code embeddings;
13.3. Code summarization and explanation;
13.4. Source-code generation from natural-language
requirements;
13.5. Generation of natural-language descriptions from
source code;
13.6. Code search and repository-scale code
understanding;
13.7. Multi-step reasoning over source code;
13.8. Retrieval-augmented code understanding;
13.9. Prompt-design strategies for source-code analysis;
13.10. Hallucinations and context-window limitations;
13.11. Limitations of large language models in code
reasoning and analysis. | CLO3,
CLO4 | - Đọc trước tài liệu;
- Giảng bài
- Bài tập cá nhân:
sử dụng RAG để hỏi–
đáp trên kho mã
nguồn
- Hoàn thiện dự án
nhóm
- Note reading
- Teaching
- Individual
exercise: using RAG
for repository-level
code question
answering
- Group-project
completion |
| Chương 14. Phân tích chương trình lai: công cụ tĩnh,
bằng chứng động và mô hình ngôn ngữ lớn
14.1 Khái niệm và sự cần thiết của phân tích chương
trình lai;
14.2 Kết hợp phân tích tĩnh với phân tích động và kiểm
thử;
14.3 Kết hợp thực thi ký hiệu với mô hình ngôn ngữ
lớn;
14.4 Kết hợp ca kiểm thử thất bại với định vị lỗi; | CLO3,
CLO4 | - Đọc trước tài liệu;
- Giảng bài
- Kết hợp phân tích
tĩnh, bằng chứng động
và mô hình ngôn ngữ
lớn
- Hoàn thiện dự án
nhóm |


---
<!-- Page 13 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
14.5 Kết hợp truy xuất mã nguồn với mô hình ngôn
ngữ lớn;
14.6 Suy luận của trí tuệ nhân tạo dựa trên bằng chứng;
14.7 Truy vết từ cảnh báo đến mã nguồn và bằng
chứng thực thi;
14.8 Tích hợp mô hình ngôn ngữ lớn vào quy trình
kiểm thử và sửa lỗi;
14.9 Tổng hợp và giải quyết xung đột giữa các nguồn
bằng chứng;
14.10 Phân tích lai có con người trong vòng kiểm soát.
Chapter 14. Hybrid Program Analysis: Static Tools,
- Note reading
Dynamic Evidence, and Large Language Models
- Teaching
14.1. Concepts and the need for hybrid program
- Combining static
analysis;
analysis, dynamic
14.2. Combining static analysis with dynamic analysis evidence, and large
and testing; language models
14.3. Combining symbolic execution with large language - Group-project
models; completion
14.4. Combining failing test cases with fault localization;
14.5. Combining code retrieval with large language
models;
14.6. Evidence-grounded artificial-intelligence
reasoning;
14.7. Traceability from warnings to source code and
runtime evidence;
14.8. Integration of large language models into testing
and repair workflows;
14.9. Evidence aggregation and conflict resolution;
14.10. Human-in-the-loop hybrid analysis.
Chương 15. Phân tích chương trình cho mã nguồn do - Đọc trước tài liệu;
trí tuệ nhân tạo sinh ra - Giảng bài
15.1 Đặc điểm và rủi ro của mã nguồn do trí tuệ nhân - Rà soát và kiểm
tạo sinh ra; chứng mã nguồn do
15.2 Lỗi logic trong mã nguồn đúng cú pháp; AI sinh
15.3 Thiếu trường hợp biên và xử lý ngoại lệ không - Hoàn thiện dự án
đầy đủ; nhóm
CLO3,
15.4 Sử dụng giao diện lập trình không tồn tại hoặc
CLO4
không phù hợp;
15.5 Xử lý lỗi và quản lý tài nguyên không đầy đủ;
15.6 Lỗ hổng bảo mật và rò rỉ thông tin bí mật;
15.7 Thư viện phụ thuộc không cần thiết hoặc không
an toàn;
15.8 Kiểm thử yếu và quá khớp theo yêu cầu gợi ý;
15.9 Rủi ro về giấy phép và nguồn gốc mã nguồn;


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 14.5 Kết hợp truy xuất mã nguồn với mô hình ngôn
ngữ lớn;
14.6 Suy luận của trí tuệ nhân tạo dựa trên bằng chứng;
14.7 Truy vết từ cảnh báo đến mã nguồn và bằng
chứng thực thi;
14.8 Tích hợp mô hình ngôn ngữ lớn vào quy trình
kiểm thử và sửa lỗi;
14.9 Tổng hợp và giải quyết xung đột giữa các nguồn
bằng chứng;
14.10 Phân tích lai có con người trong vòng kiểm soát.
Chapter 14. Hybrid Program Analysis: Static Tools,
Dynamic Evidence, and Large Language Models
14.1. Concepts and the need for hybrid program
analysis;
14.2. Combining static analysis with dynamic analysis
and testing;
14.3. Combining symbolic execution with large language
models;
14.4. Combining failing test cases with fault localization;
14.5. Combining code retrieval with large language
models;
14.6. Evidence-grounded artificial-intelligence
reasoning;
14.7. Traceability from warnings to source code and
runtime evidence;
14.8. Integration of large language models into testing
and repair workflows;
14.9. Evidence aggregation and conflict resolution;
14.10. Human-in-the-loop hybrid analysis. |  | - Note reading
- Teaching
- Combining static
analysis, dynamic
evidence, and large
language models
- Group-project
completion |
| Chương 15. Phân tích chương trình cho mã nguồn do
trí tuệ nhân tạo sinh ra
15.1 Đặc điểm và rủi ro của mã nguồn do trí tuệ nhân
tạo sinh ra;
15.2 Lỗi logic trong mã nguồn đúng cú pháp;
15.3 Thiếu trường hợp biên và xử lý ngoại lệ không
đầy đủ;
15.4 Sử dụng giao diện lập trình không tồn tại hoặc
không phù hợp;
15.5 Xử lý lỗi và quản lý tài nguyên không đầy đủ;
15.6 Lỗ hổng bảo mật và rò rỉ thông tin bí mật;
15.7 Thư viện phụ thuộc không cần thiết hoặc không
an toàn;
15.8 Kiểm thử yếu và quá khớp theo yêu cầu gợi ý;
15.9 Rủi ro về giấy phép và nguồn gốc mã nguồn; | CLO3,
CLO4 | - Đọc trước tài liệu;
- Giảng bài
- Rà soát và kiểm
chứng mã nguồn do
AI sinh
- Hoàn thiện dự án
nhóm |


---
<!-- Page 14 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
15.10 Danh sách kiểm tra để kiểm chứng mã nguồn do
trí tuệ nhân tạo sinh ra;
15.11 Kết hợp phân tích tĩnh, kiểm thử động và rà soát
bảo mật;
15.12 Trách nhiệm và phê duyệt của con người.
Chapter 15. Program Analysis for AI-Generated Code - Note reading
15.1. Characteristics and risks of AI-generated code; - Teaching
15.2. Logical defects in syntactically correct code; - Reviewing and
15.3. Missing edge cases and inadequate exception verifying AI-generated
handling; code
15.4. Use of nonexistent or inappropriate application - Group-project
programming interfaces; completion
15.5. Inadequate error handling and resource
management;
15.6. Security vulnerabilities and secret leakage;
15.7. Unnecessary or insecure software dependencies;
15.8. Weak testing and overfitting to prompts;
15.9. Licensing and code-provenance risks;
15.10. Verification checklists for AI-generated code;
15.11. Combining static analysis, dynamic testing, and
security review;
15.12. Human responsibility and approval.
Chương 16. Dự án tổng kết và hướng nghiên cứu - Đọc trước tài liệu;
16.1 Xác định vấn đề và mục tiêu của dự án; - Giảng bài
16.2 Thiết kế một công cụ hoặc quy trình phân tích - Hoàn thiện dự án
chương trình; nhóm
16.3 Tích hợp trí tuệ nhân tạo vào quy trình phân tích; - Xây dựng
16.4 Xây dựng bộ dữ liệu, bộ chuẩn và đường cơ sở benchmark, baseline
đánh giá; và các chỉ số đánh giá
16.5 Đánh giá độ chính xác, cảnh báo sai và lỗi bị bỏ
sót;
16.6 Xác định vấn đề và mục tiêu của dự án;
16.7 Đánh giá tác động của mô hình ngôn ngữ lớn;
CLO4,
16.8 Đánh giá tính đúng và độ tin cậy của bản vá;
CLO5
16.9 Bảo đảm tính tái lập của thực nghiệm;
16.10 Phân tích giới hạn và các nguy cơ đối với tính hợp
lệ;
16.11 Đạo đức nghiên cứu và trách nhiệm của con
người;
Chapter 16. Capstone Project and Research Directions
- Note reading
16.1. Identification of the project problem and objectives;
- Teaching
16.2. Design of a program-analysis tool or workflow;
- Group-project
16.3. Integration of artificial intelligence into the
completion
analysis process;


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 15.10 Danh sách kiểm tra để kiểm chứng mã nguồn do
trí tuệ nhân tạo sinh ra;
15.11 Kết hợp phân tích tĩnh, kiểm thử động và rà soát
bảo mật;
15.12 Trách nhiệm và phê duyệt của con người.
Chapter 15. Program Analysis for AI-Generated Code
15.1. Characteristics and risks of AI-generated code;
15.2. Logical defects in syntactically correct code;
15.3. Missing edge cases and inadequate exception
handling;
15.4. Use of nonexistent or inappropriate application
programming interfaces;
15.5. Inadequate error handling and resource
management;
15.6. Security vulnerabilities and secret leakage;
15.7. Unnecessary or insecure software dependencies;
15.8. Weak testing and overfitting to prompts;
15.9. Licensing and code-provenance risks;
15.10. Verification checklists for AI-generated code;
15.11. Combining static analysis, dynamic testing, and
security review;
15.12. Human responsibility and approval. |  | - Note reading
- Teaching
- Reviewing and
verifying AI-generated
code
- Group-project
completion |
| Chương 16. Dự án tổng kết và hướng nghiên cứu
16.1 Xác định vấn đề và mục tiêu của dự án;
16.2 Thiết kế một công cụ hoặc quy trình phân tích
chương trình;
16.3 Tích hợp trí tuệ nhân tạo vào quy trình phân tích;
16.4 Xây dựng bộ dữ liệu, bộ chuẩn và đường cơ sở
đánh giá;
16.5 Đánh giá độ chính xác, cảnh báo sai và lỗi bị bỏ
sót;
16.6 Xác định vấn đề và mục tiêu của dự án;
16.7 Đánh giá tác động của mô hình ngôn ngữ lớn;
16.8 Đánh giá tính đúng và độ tin cậy của bản vá;
16.9 Bảo đảm tính tái lập của thực nghiệm;
16.10 Phân tích giới hạn và các nguy cơ đối với tính hợp
lệ;
16.11 Đạo đức nghiên cứu và trách nhiệm của con
người;
Chapter 16. Capstone Project and Research Directions
16.1. Identification of the project problem and objectives;
16.2. Design of a program-analysis tool or workflow;
16.3. Integration of artificial intelligence into the
analysis process; | CLO4,
CLO5 | - Đọc trước tài liệu;
- Giảng bài
- Hoàn thiện dự án
nhóm
- Xây dựng
benchmark, baseline
và các chỉ số đánh giá
- Note reading
- Teaching
- Group-project
completion |


---
<!-- Page 15 -->

CĐR Hoạt động dạy và
Nội dung học học
Content phần Teaching & Learning
CLO Activities
16.4. Construction of datasets, benchmarks, and - Development of
evaluation baselines; benchmarks,
16.5. Evaluation of accuracy, false positives, and false baselines, and
negatives; evaluation metrics
16.6. Evaluation of the effects of large language models;
16.7. Evaluation of patch correctness and reliability;
16.8. Experimental reproducibility;
16.9. Analysis of limitations and threats to validity;
16.10. Research ethics and human responsibility;
16.11. Presentation of results and discussion of open
research problems.
Thảo luận, bảo vệ Bài tập lớn - Phản biện chéo
- Sinh viên thuyết trình và bảo vệ BTL giữa các nhóm
- Thảo luận các vấn đề nghiên cứu mở.
- Giảng viên góp ý, hướng dẫn, định hướng
Discussion and presentation CLO5
- Assignment presentation
- Cross-group peer
- Discussion of limitations and future research
review
directions
- Comments
6. Tài liệu học tập (Learning materials)
Tài liệu bắt buộc (Required readings)
[1] Nguyên lý và kỹ thuật phân tích chương trình trong kỷ nguyên trí tuệ nhân tạo. Giáo
trình của ĐHBKHN
[2] Nielson, Nielson, and Hankin. Principles of Program Analysis. Springer, 2010. ISBN:
9783642084744.
[3] A. Møller and M. I. Schwartzbach, Static Program Analysis. Aarhus, Denmark:
Department of Computer Science, Aarhus University, 2024.
[4] C. E. Jimenez, J. Yang, A. Wettig, S. Yao, K. Pei, O. Press, and K. Narasimhan,
"SWE-bench: Can Language Models Resolve Real-World GitHub Issues?"
(arXiv:2310.06770, 2023 / Proc. ICLR, 2024)
Tài liệu tham khảo (Recommended readings)
[1] Khoá học tương tự của Trường CMP - CMU Program Analysis
https://www.cs.cmu.edu/~aldrich/courses/17-355-17sp/syllabus.html
7. Thông tin ban hành (Issuance Information)
Quyết định phê duyệt, ban hành (Approval and Issuance Decision Number): Quyết định
số ngày tháng năm .
Decision No.:, dated .


| Nội dung
Content | CĐR
học
phần
CLO | Hoạt động dạy và
học
Teaching & Learning
Activities |
| --- | --- | --- |
| 16.4. Construction of datasets, benchmarks, and
evaluation baselines;
16.5. Evaluation of accuracy, false positives, and false
negatives;
16.6. Evaluation of the effects of large language models;
16.7. Evaluation of patch correctness and reliability;
16.8. Experimental reproducibility;
16.9. Analysis of limitations and threats to validity;
16.10. Research ethics and human responsibility;
16.11. Presentation of results and discussion of open
research problems. |  | - Development of
benchmarks,
baselines, and
evaluation metrics |
| Thảo luận, bảo vệ Bài tập lớn
- Sinh viên thuyết trình và bảo vệ BTL
- Thảo luận các vấn đề nghiên cứu mở.
- Giảng viên góp ý, hướng dẫn, định hướng
Discussion and presentation
- Assignment presentation
- Discussion of limitations and future research
directions
- Comments | CLO5 | - Phản biện chéo
giữa các nhóm
- Cross-group peer
review |
