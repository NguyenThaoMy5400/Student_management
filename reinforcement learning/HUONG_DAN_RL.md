# Tài liệu Hướng dẫn Xây dựng Ứng dụng Tư vấn Chọn Môn học bằng Reinforcement Learning (Q-Learning)

Tài liệu này gồm hai phần chính:
- **Phần A**: Lý thuyết chi tiết và quy trình tổng quát áp dụng **Reinforcement Learning (Học củng cố)**.
- **Phần B**: Áp dụng cụ thể vào bài toán **Tư vấn chọn môn học** với 2 file:
  - `q_learning_advisor.py`: Lõi thuật toán Q-Learning, môi trường mô phỏng, lưu/tải bảng Q và vẽ biểu đồ hội tụ.
  - `demo_tkinter.py`: Giao diện desktop Tkinter tối giản để chọn sinh viên và xem kết quả tư vấn môn học theo bảng Q đã huấn luyện.

---

# PHẦN A. LÝ THUYẾT VÀ CÁC BƯỚC ÁP DỤNG REINFORCEMENT LEARNING

## A.1. Khái niệm Reinforcement Learning (Học củng cố)

**Reinforcement Learning (RL — Học củng cố)** là một nhánh của Học máy (Machine Learning), trong đó một tác tử (**Agent**) tự học cách ra quyết định thông qua **thử và sai (trial and error)** khi tương tác trực tiếp với một môi trường (**Environment**). Khác với học có giám sát (cần bộ dữ liệu có sẵn nhãn đúng), RL chỉ cung cấp tín hiệu phản hồi là **phần thưởng (Reward)** — tốt thì thưởng, sai/rủi ro thì phạt — và mục tiêu của Agent là **tối đa hóa tổng phần thưởng dài hạn**.

| Tiêu chí | Supervised Learning | Unsupervised Learning | Reinforcement Learning |
| :--- | :--- | :--- | :--- |
| **Dữ liệu đầu vào** | Dữ liệu có nhãn `(x, y)` | Dữ liệu không nhãn `x` | Tương tác `(s, a, r, s')` |
| **Phản hồi** | Biết ngay đáp án đúng/sai | Không có phản hồi | Phần thưởng `r` (có thể trễ) |
| **Mục tiêu** | Dự đoán chính xác nhãn | Tìm cấu trúc / gom cụm | Học chính sách hành động tối ưu |

---

## A.2. Các thành phần cơ bản trong RL

1. **Agent (Tác tử)**: Thực thể học và đưa ra quyết định (ví dụ: robot, AI chơi game, hệ thống tư vấn).
2. **Environment (Môi trường)**: Thế giới bên ngoài nơi Agent hoạt động và phản hồi lại sau mỗi hành động.
3. **State ($s \in S$ — Trạng thái)**: Thông tin mô tả tình huống hiện tại của môi trường mà Agent quan sát được.
4. **Action ($a \in A$ — Hành động)**: Tập các lựa chọn mà Agent có thể thực hiện tại trạng thái $s$.
5. **Reward ($r \in \mathbb{R}$ — Phần thưởng)**: Giá trị số đánh giá mức độ tốt hay xấu của hành động vừa thực hiện.
6. **Policy ($\pi$ — Chính sách)**: Chiến lược quyết định hành động của Agent tại mỗi trạng thái ($\pi(s) = a$).
7. **Value Function ($V(s)$ hoặc $Q(s, a)$ — Hàm giá trị)**:
   - $V(s)$: Tổng phần thưởng kỳ vọng trong tương lai nếu bắt đầu từ trạng thái $s$.
   - $Q(s, a)$: Tổng phần thưởng kỳ vọng nếu ở trạng thái $s$, thực hiện hành động $a$, sau đó đi theo chính sách tối ưu.
8. **Episode (Tập/Lượt mô phỏng)**: Một chuỗi tương tác từ trạng thái bắt đầu đến khi kết thúc (hoặc hết số bước tối đa).

### Vòng lặp tương tác Agent – Environment (MDP)

Hầu hết bài toán RL được mô hình hóa dưới dạng **Quá trình quyết định Markov (Markov Decision Process — MDP)**, trong đó trạng thái mới $s'$ chỉ phụ thuộc vào trạng thái hiện tại $s$ và hành động hiện tại $a$:

```mermaid
flowchart LR
    A["Agent (Tác tử)"] -- "Action (a_t)" --> E["Environment (Môi trường)"]
    E -- "State (s_{t+1}), Reward (r_t)" --> A
```

Ở mỗi bước thời gian $t$:
1. Agent quan sát trạng thái hiện tại $s_t$.
2. Agent chọn hành động $a_t$ theo chính sách $\pi$.
3. Môi trường chuyển sang trạng thái mới $s_{t+1}$ và trả về phần thưởng $r_t$.
4. Agent dùng bộ $(s_t, a_t, r_t, s_{t+1})$ để cập nhật kiến thức (ví dụ cập nhật bảng Q).

---

## A.3. Hai nguyên lý quan trọng trong RL

### 1. Tổng phần thưởng chiết khấu (Discounted Return)
Agent không chỉ quan tâm đến phần thưởng ngay lập tức mà quan tâm đến **tổng phần thưởng tích lũy trong tương lai**:

$$G_t = r_t + \gamma r_{t+1} + \gamma^2 r_{t+2} + \dots = \sum_{k=0}^{\infty} \gamma^k r_{t+k}$$

- $\gamma \in [0, 1]$ là **hệ số chiết khấu (discount factor)**:
  - $\gamma$ gần `0`: Agent "thiển cận", chỉ ưu tiên phần thưởng trước mắt.
  - $\gamma$ gần `1`: Agent coi trọng phần thưởng dài hạn.

### 2. Cân bằng giữa Khám phá và Khai thác (Exploration vs. Exploitation)
- **Exploration (Khám phá)**: Thử các hành động mới để tìm xem liệu có lựa chọn nào tốt hơn không.
- **Exploitation (Khai thác)**: Chọn hành động đang được đánh giá tốt nhất theo kiến thức đã học.

Cách giải quyết phổ biến và đơn giản nhất là **chính sách $\epsilon$-greedy**:
- Với xác suất $\epsilon$: chọn hành động **ngẫu nhiên** (khám phá).
- Với xác suất $1 - \epsilon$: chọn hành động có **$Q(s, a)$ lớn nhất** (khai thác).

---

## A.4. Phân loại ngắn gọn các thuật toán RL

- **Model-based vs. Model-free**:
  - *Model-based*: Agent biết trước hoặc tự học mô hình chuyển trạng thái của môi trường.
  - *Model-free*: Agent không cần biết trước quy luật môi trường, chỉ học trực tiếp từ mẫu tương tác (ví dụ: **Q-Learning**, SARSA, DQN).
- **Theo cách học chính sách**:
  - *Value-based*: Học hàm giá trị $Q(s, a)$ rồi chọn hành động lớn nhất (ví dụ: **Q-Learning**, Deep Q-Network).
  - *Policy-based*: Học trực tiếp hàm chính sách $\pi(a|s)$ (ví dụ: REINFORCE).
  - *Actor-Critic*: Kết hợp cả hai (ví dụ: A2C, PPO).

---

## A.5. Thuật toán Q-Learning và công thức Bellman

**Q-Learning** là thuật toán *model-free, value-based, off-policy* phù hợp nhất khi không gian trạng thái và hành động hữu hạn, đủ nhỏ để lưu bằng ma trận (bảng **Q-table** kích thước `num_states × num_actions`).

### Quy tắc cập nhật Q-table

$$Q(s, a) \leftarrow Q(s, a) + \alpha \left[ r + \gamma \max_{a'} Q(s', a') - Q(s, a) \right]$$

Trong đó:
- $Q(s, a)$: Giá trị Q hiện tại của cặp (trạng thái $s$, hành động $a$).
- $\alpha \in (0, 1]$: **Tốc độ học (learning rate)** — quyết định mức độ cập nhật thông tin mới. $\alpha$ nhỏ giúp học ổn định, $\alpha$ lớn học nhanh nhưng dễ dao động.
- $r + \gamma \max_{a'} Q(s', a')$: **Mục tiêu TD (TD Target)** — gồm phần thưởng thực tế nhận được cộng với giá trị tốt nhất ước lượng được ở trạng thái kế tiếp $s'$.
- $\left[ r + \gamma \max_{a'} Q(s', a') - Q(s, a) \right]$: **Sai số TD (TD Error)** — độ lệch giữa ước lượng mới và ước lượng cũ.

### Các bước thực thi Q-Learning chuẩn
1. Khởi tạo bảng $Q(s, a) = 0$ với mọi $s, a$.
2. Lặp qua từng `episode`:
   - Khởi tạo trạng thái ban đầu $s$.
   - Lặp cho đến khi kết thúc episode:
     1. Chọn hành động $a$ từ $s$ theo $\epsilon$-greedy.
     2. Thực hiện $a$, quan sát phần thưởng $r$ và trạng thái mới $s'$.
     3. Cập nhật $Q(s, a)$ theo công thức Bellman.
     4. Gán $s \leftarrow s'$.
   - Kiểm tra điều kiện dừng sớm (nếu mức thay đổi lớn nhất của bảng Q nhỏ hơn ngưỡng `tolerance`).
3. Sau khi huấn luyện, chính sách tối ưu tại bất kỳ trạng thái $s$ nào là:
   $$\pi^*(s) = \arg\max_a Q(s, a)$$

---

## A.6. Các bước tổng quát để áp dụng RL vào một bài toán thực tế

1. **Bước 1 — Xác định bài toán & mục tiêu**: Đảm bảo bài toán có thể biểu diễn dưới dạng chuỗi ra quyết định và có thể đo lường kết quả tốt/xấu.
2. **Bước 2 — Thiết kế không gian trạng thái (State)**: Chọn các đặc trưng quan trọng nhất; nếu dùng Q-Learning dạng bảng thì cần **rời rạc hóa (discretization)** các biến liên tục thành các nhóm/mức hữu hạn.
3. **Bước 3 — Thiết kế không gian hành động (Action)**: Liệt kê đầy đủ các lựa chọn hợp lệ mà Agent có thể thực hiện.
4. **Bước 4 — Thiết kế hàm phần thưởng (Reward)**: Đây là bước quyết định hành vi của Agent. Phần thưởng phải phản ánh đúng mục tiêu mong muốn, tránh để Agent tìm "mẹo" gian lận (reward hacking).
5. **Bước 5 — Xây dựng môi trường mô phỏng (Environment)**: Cung cấp hàm thực hiện hành động nhận `(state, action)` và trả về `(new_state, reward, done)`.
6. **Bước 6 — Chọn thuật toán và siêu tham số**: Chọn thuật toán phù hợp (bài toán nhỏ → Q-Learning bảng), thiết lập $\alpha, \gamma, \epsilon$, số episode và ngưỡng hội tụ.
7. **Bước 7 — Huấn luyện và theo dõi hội tụ**: Vẽ biểu đồ **Total Reward qua các episode** (hoặc đường trung bình trượt) và kiểm tra xem chính sách thu được có hợp lý với trực giác nghiệp vụ hay không.
8. **Bước 8 — Lưu mô hình và triển khai ứng dụng**: Lưu bảng Q đã huấn luyện (ví dụ file `.npy`, `.json`), nạp lại vào giao diện người dùng (Tkinter, Web, API) để suy luận nhanh mà không cần huấn luyện lại mỗi lần sử dụng.

---

# PHẦN B. ÁP DỤNG VÀO BÀI TOÁN TƯ VẤN CHỌN MÔN HỌC

## 1. Ánh xạ bài toán tư vấn chọn môn học sang RL

Từ lý thuyết ở Phần A, bài toán thực tế của đề tài được ánh xạ cụ thể như sau:

| Thành phần RL | Trong bài toán tư vấn chọn môn học |
| :--- | :--- |
| **Agent** | Hệ thống tư vấn chọn môn học |
| **Environment** | Môi trường mô phỏng kết quả học tập của sinh viên |
| **State ($s$)** | 5 mức năng lực rời rạc hóa từ GPA (thang 10) |
| **Action ($a$)** | 6 môn học tương ứng với 3 mức độ khó (`Dễ`, `Trung bình`, `Khó`) |
| **Reward ($r$)** | Điểm thưởng dựa trên điểm số mô phỏng và độ phù hợp giữa năng lực với độ khó môn |
| **Policy ($\pi$)** | Tại trạng thái $s$, chọn môn học có giá trị $Q(s, a)$ cao nhất |

---

## 2. Cấu trúc thư mục

```text
reinforcement learning/
├── q_learning_advisor.py   # Lõi Q-learning và môi trường mô phỏng
├── demo_tkinter.py         # Giao diện Tkinter demo tư vấn môn học
├── q_table.npy             # Bảng Q (5 x 6) đã huấn luyện sẵn (tự sinh khi chạy)
└── HUONG_DAN_RL.md         # Tài liệu hướng dẫn này
```

---

## 3. Các bước cài đặt môi trường

Đảm bảo Python đang dùng có cài sẵn `numpy`, `matplotlib` (và `tkinter` đi kèm sẵn Python trên Windows):

```powershell
pip install numpy matplotlib
```

> Lưu ý: Trong dự án này, môi trường `.venv` phục vụ Django chưa cài `numpy` / `matplotlib`, nên hãy chạy demo RL bằng Python hệ thống (`python`).

---

## 4. Step-by-step xây dựng file `q_learning_advisor.py`

File `q_learning_advisor.py` được chia thành 3 phần rõ ràng, bám sát phong cách của `Gridworld.py` và `conLacNguoc.py`.

### Bước 1: Import thư viện và định nghĩa môi trường
Khai báo các thư viện `os`, `random`, `numpy`, `matplotlib.pyplot`, sau đó định nghĩa:
- `STATE_NAMES`: 5 mức trạng thái năng lực theo GPA:
  - `0`: `Yếu (< 5.0)`
  - `1`: `Trung bình (5.0 - 6.4)`
  - `2`: `Khá (6.5 - 7.4)`
  - `3`: `Giỏi (7.5 - 8.4)`
  - `4`: `Xuất sắc (>= 8.5)`
- `COURSES`: 6 môn học (`CS101`, `IT102` mức **Dễ**; `DB201`, `OOP202` mức **Trung bình**; `DSA301`, `AI302` mức **Khó**).
- `SAMPLE_STUDENTS`: 7 sinh viên mẫu (dùng cho demo khi chưa kết nối trực tiếp MySQL).
- Các siêu tham số Q-learning:
  - `ALPHA = 0.1`
  - `GAMMA = 0.9`
  - `EPSILON = 0.2`
  - `NUM_EPISODES = 2000`
  - `STEPS_PER_EPISODE = 5`
  - `TOLERANCE = 1e-4`
- `Q_TABLE_PATH`: Đường dẫn lưu bảng Q (`q_table.npy`) cùng thư mục với file code.

### Bước 2: Rời rạc hóa trạng thái — `get_state(gpa)`
Tương tự hàm `getBox1()` trong `conLacNguoc.py`, hàm này chuyển đổi giá trị GPA liên tục `[0.0, 10.0]` thành chỉ số nguyên `0..4`:
- `< 5.0` → `0`
- `< 6.5` → `1`
- `< 7.5` → `2`
- `< 8.5` → `3`
- `>= 8.5` → `4`

### Bước 3: Tính điểm kỳ vọng — `get_expected_score(gpa, difficulty)`
Mô phỏng điểm trung bình mà sinh viên có thể đạt được theo độ khó môn học:
- Mốc GPA yêu cầu nền cho từng mức độ khó:
  - `difficulty = 1` (Dễ) → `4.5`
  - `difficulty = 2` (Trung bình) → `6.3`
  - `difficulty = 3` (Khó) → `7.8`
- Tính `diff = gpa - req_gpa`:
  - Nếu `diff >= 0` (đủ năng lực): `score = min(9.8, 7.2 + 0.55 * diff)`.
  - Nếu `diff < 0` (dưới mức yêu cầu): `score = max(1.5, 6.2 + 1.35 * diff)` (điểm giảm mạnh hơn để phản ánh rủi ro điểm thấp/trượt).

### Bước 4: Chính sách chọn hành động — `choose_action(Q, state, epsilon)`
Áp dụng chiến lược **$\epsilon$-greedy** (giống `Gridworld.py`):
- Với xác suất `epsilon`: chọn ngẫu nhiên 1 môn (`random.randint(0, NUM_ACTIONS - 1)`) để **khám phá** (exploration).
- Với xác suất `1 - epsilon`: chọn môn có giá trị Q lớn nhất (`np.argmax(Q[state, :])`) để **khai thác** (exploitation).

### Bước 5: Mô phỏng bước học và tính phần thưởng — `take_action(gpa, action)`
Hàm nhận `(gpa, action)` và trả về `(new_gpa, new_state, score, reward)`:
1. Cộng nhiễu ngẫu nhiên nhỏ `np.random.normal(0, 0.45)` vào `expected_score` và giới hạn trong `[0.0, 10.0]`.
2. **Thưởng theo điểm đạt được**:
   - `>= 8.5`: `+10`
   - `>= 7.5`: `+7`
   - `>= 6.5`: `+4`
   - `>= 5.0`: `+1`
   - `< 5.0`: `-8` (phạt mạnh rủi ro trượt/điểm yếu)
3. **Thưởng/phạt theo độ phù hợp giữa năng lực (`state`) và độ khó (`difficulty`)** (reward shaping):
   - `state = 0` (Yếu): ưu tiên Dễ (`+6`), phạt TB (`-2`), phạt mạnh Khó (`-8`).
   - `state = 1` (Trung bình): ưu tiên Dễ (`+5`), TB (`+3`), phạt Khó (`-6`).
   - `state = 2` (Khá): ưu tiên TB (`+7`), Dễ (`0`), phạt Khó (`-3`).
   - `state = 3` (Giỏi): ưu tiên Khó (`+8`), TB (`+4`), phạt nhẹ Dễ (`-2`).
   - `state = 4` (Xuất sắc): ưu tiên Khó (`+10`), TB (`+2`), phạt Dễ (`-4`).
4. Cập nhật GPA mới theo trung bình có trọng số:
   ```python
   new_gpa = float(np.clip(0.8 * gpa + 0.2 * score, 0.0, 10.0))
   new_state = get_state(new_gpa)
   ```

### Bước 6: Huấn luyện Agent — `train_q_learning(...)`
1. Khởi tạo `Q = np.zeros((NUM_STATES, NUM_ACTIONS))` (kích thước `5 x 6`).
2. Lặp qua `NUM_EPISODES = 2000` episode:
   - Sinh ngẫu nhiên GPA ban đầu trong `[3.0, 9.8]`.
   - Lặp `STEPS_PER_EPISODE = 5` bước chọn môn:
     - Gọi `choose_action` và `take_action`.
     - Cập nhật ô `Q[state, action]` theo công thức Q-learning.
     - Theo dõi sai số lớn nhất `max_delta` trong episode.
     - Chuyển sang `new_gpa`, `new_state` và cộng dồn `total_reward`.
   - Dừng sớm khi đã qua tối thiểu 500 episode và `max_delta < TOLERANCE`.
3. Lưu bảng Q ra file `q_table.npy` bằng `np.save()`.

### Bước 7: Tải bảng Q và tư vấn môn học
- `load_or_train_q_table()`: Nếu đã có `q_table.npy` đúng kích thước `(5, 6)` thì tải lên dùng ngay; nếu chưa có thì tự huấn luyện mới.
- `advise_courses(gpa, Q, top_k=3)`:
  1. Xác định `state = get_state(gpa)`.
  2. Lấy hàng `Q[state, :]` và sắp xếp chỉ số môn theo Q-value giảm dần (`np.argsort(q_values)[::-1]`).
  3. Với mỗi môn, tính thêm `predicted_score` và gán nhãn `chance` (`Rất cao`, `Cao`, `Trung bình`, `Thấp`, `Rất thấp (rủi ro)`).
  4. Trả về dictionary chứa thông tin trạng thái, `top_courses` và `all_courses`.

### Bước 8: Vẽ biểu đồ hội tụ — `plot_training_rewards(episode_rewards)`
Dùng `matplotlib` vẽ tổng phần thưởng qua từng episode kèm đường **trung bình trượt (moving average 50 episode)** để quan sát quá trình học và hội tụ của Agent.

---

## 5. Step-by-step xây dựng giao diện `demo_tkinter.py`

Giao diện được thiết kế theo tông màu mặc định tối giản (**trắng – xám – đen**, không icon, không màu nổi) và tách riêng thành class `CourseAdvisorApp`.

### Bước 1: Khởi tạo ứng dụng (`__init__`)
- Tạo cửa sổ kích thước `820x620` (tối thiểu `760x560`).
- Gọi `self.Q = load_or_train_q_table()` để nạp bảng Q đã huấn luyện sẵn.
- Gọi `self._build_ui()` để dựng giao diện.
- Tự động chọn sinh viên đầu tiên (`self.student_combo.current(0)`) và gọi `self.on_select_student()` để hiển thị kết quả ngay khi mở.

### Bước 2: Dựng bố cục giao diện (`_build_ui`)
1. **Tiêu đề**: Nhãn `TƯ VẤN CHỌN MÔN HỌC BẰNG Q-LEARNING`.
2. **Khung 1 — Thông tin sinh viên**:
   - `ttk.Combobox` (chế độ `readonly`) liệt kê `SAMPLE_STUDENTS` theo định dạng `Mã SV - Họ tên (GPA: x.x)`.
   - Nút `Tư vấn môn học` gọi `self.on_advise`.
   - Nhãn `self.state_label` hiển thị `[State i] Tên trạng thái | GPA = ...`.
3. **Khung 2 — Kết quả tư vấn môn học**:
   - `ttk.Treeview` gồm 8 cột: `Hạng`, `Mã môn`, `Tên môn học`, `Độ khó`, `Tín chỉ`, `Điểm dự đoán`, `Khả năng điểm cao`, `Q-value`.
   - Tag `top` (nền xám nhạt `#e6e6e6`, chữ in đậm) dùng để đánh dấu 2 môn xếp hạng cao nhất.
4. **Khung 3 — Bảng Q-table hiện tại (5 × 6)**:
   - `ttk.Treeview` hiển thị toàn bộ 5 hàng trạng thái × 6 cột môn học.
   - Tag `active_state` (nền xám nhạt `#e6e6e6`, chữ in đậm) đánh dấu hàng trạng thái của sinh viên đang xem.
5. **Thanh nút chức năng phía dưới**:
   - `Huấn luyện lại Agent` → gọi `self.on_retrain`.
   - `Xem biểu đồ hội tụ` → gọi `self.on_show_plot`.
   - `Thoát` → đóng cửa sổ.

### Bước 3: Xử lý sự kiện
- `on_select_student()`: Khi đổi sinh viên trong Combobox sẽ tự động gọi `on_advise()`.
- `on_advise()`:
  1. Lấy GPA của sinh viên đang chọn trong `SAMPLE_STUDENTS`.
  2. Gọi `advise_courses(gpa, self.Q, top_k=3)`.
  3. Cập nhật nhãn trạng thái, làm mới bảng kết quả tư vấn (tô xám nhạt top 2 môn).
  4. Gọi `_refresh_q_table(active_state=result["state_index"])` để làm mới bảng Q và tô xám nhạt hàng trạng thái hiện tại.
- `on_retrain()`: Gọi lại `train_q_learning()`, cập nhật `self.Q`, lưu lại `q_table.npy`, làm mới giao diện và hiện thông báo hoàn tất.
- `on_show_plot()`: Gọi `plot_training_rewards(self.last_rewards)`. Nếu người dùng chưa huấn luyện lại trong phiên làm việc hiện tại thì sẽ huấn luyện nhanh để lấy dữ liệu `rewards` trước khi vẽ biểu đồ.

---

## 6. Kết quả chạy kiểm thử mẫu

Sau khi huấn luyện 2000 episode với `seed=42`, bảng Q thu được cho ra chính sách hợp lý ở cả 5 mức năng lực:

| GPA mẫu | Trạng thái (`State`) | Môn khuyên chọn #1 | Môn khuyên chọn #2 |
| :---: | :--- | :--- | :--- |
| `4.2` | Yếu (`< 5.0`) | `CS101` (Dễ, Q = `106.50`) | `IT102` (Dễ, Q = `97.02`) |
| `5.8` | Trung bình (`5.0 - 6.4`) | `CS101` (Dễ, Q = `124.65`) | `IT102` (Dễ, Q = `122.41`) |
| `6.9` | Khá (`6.5 - 7.4`) | `DB201` (Trung bình, Q = `125.93`) | `OOP202` (Trung bình, Q = `124.39`) |
| `7.9` | Giỏi (`7.5 - 8.4`) | `DSA301` (Khó, Q = `123.11`) | `CS101` (Dễ, Q = `121.35`) |
| `9.1` | Xuất sắc (`>= 8.5`) | `AI302` (Khó, Q = `135.00`) | `DB201` (Trung bình, Q = `128.03`) |

---

## 7. Cách chạy ứng dụng

```powershell
cd "reinforcement learning"

# 1. Chạy huấn luyện, in bảng Q ra console và vẽ biểu đồ hội tụ
python q_learning_advisor.py

# 2. Chạy ứng dụng giao diện Tkinter demo
python demo_tkinter.py
```

---

## 8. Hướng mở rộng tiếp theo (nếu cần tích hợp vào đề tài chính)
1. **Kết nối CSDL MySQL thực tế**: Thay danh sách `SAMPLE_STUDENTS` và `COURSES` bằng truy vấn SQL từ bảng `academics_student_profile`, `academics_subject`, `grading_grade` (hoặc gọi REST API của Django).
2. **Loại trừ môn đã học**: Lọc bỏ các môn sinh viên đã qua (`is_passed = True`) trước khi xếp hạng gợi ý.
3. **Huấn luyện từ dữ liệu thật**: Dùng lịch sử điểm thực tế của các khóa trước để ước lượng phân phối điểm trong `get_expected_score()` thay vì công thức mô phỏng cố định.
