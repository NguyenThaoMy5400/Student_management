import os
import random
import numpy as np
import matplotlib.pyplot as plt


# Danh sách 5 mức trạng thái năng lực theo GPA 
STATE_NAMES = [
    "Yếu (< 5.0)",
    "Trung bình (5.0 - 6.4)",
    "Khá (6.5 - 7.4)",
    "Giỏi (7.5 - 8.4)",
    "Xuất sắc (>= 8.5)",
]

# Danh sách 6 môn học
COURSES = [
    {"code": "CS101", "name": "Nhập môn Lập trình",          "credits": 3, "difficulty": 1, "level": "Dễ"},
    {"code": "IT102", "name": "Tin học cơ sở",               "credits": 2, "difficulty": 1, "level": "Dễ"},
    {"code": "DB201", "name": "Cơ sở dữ liệu",               "credits": 3, "difficulty": 2, "level": "Trung bình"},
    {"code": "OOP202", "name": "Lập trình hướng đối tượng",  "credits": 3, "difficulty": 2, "level": "Trung bình"},
    {"code": "DSA301", "name": "Cấu trúc dữ liệu & GT",      "credits": 4, "difficulty": 3, "level": "Khó"},
    {"code": "AI302", "name": "Trí tuệ nhân tạo",            "credits": 3, "difficulty": 3, "level": "Khó"},
]

# Danh sách sinh viên mẫu
SAMPLE_STUDENTS = [
    {"code": "SV001", "name": "Nguyễn Văn An",     "major": "CNTT", "gpa": 4.2},
    {"code": "SV002", "name": "Trần Thị Bình",     "major": "CNTT", "gpa": 5.8},
    {"code": "SV003", "name": "Lê Hoàng Cường",    "major": "CNTT", "gpa": 6.9},
    {"code": "SV004", "name": "Phạm Minh Dung",    "major": "KTPM", "gpa": 7.9},
    {"code": "SV005", "name": "Hoàng Gia Em",      "major": "KHMT", "gpa": 9.1},
    {"code": "SV006", "name": "Vũ Ngọc Phương",    "major": "CNTT", "gpa": 6.2},
    {"code": "SV007", "name": "Đặng Quốc Gia",     "major": "KTPM", "gpa": 8.6},
]

NUM_STATES = len(STATE_NAMES)
NUM_ACTIONS = len(COURSES)

# Tham số Q-learning
ALPHA = 0.1        
GAMMA = 0.9       
EPSILON = 0.2      
NUM_EPISODES = 2000
STEPS_PER_EPISODE = 5
TOLERANCE = 1e-4

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
Q_TABLE_PATH = os.path.join(BASE_DIR, "q_table.npy")



# Hàm chuyển GPA thành 5 trạng thái
def get_state(gpa):
    if gpa < 5.0:
        return 0   
    elif gpa < 6.5:
        return 1   
    elif gpa < 7.5:
        return 2   
    elif gpa < 8.5:
        return 3   
    else:
        return 4  

# Tính điểm kỳ vọng trung bình của sinh viên khi học 1 môn có độ khó nhất định.
def get_expected_score(gpa, difficulty):
    req_gpa_dict = {
    1: 4.5,
    2: 6.3,
    3: 7.8
    }

    req_gpa = req_gpa_dict[difficulty]
    diff = gpa - req_gpa

    if diff >= 0:
        score = min(9.8, 7.2 + 0.55 * diff)
    else:
        score = max(1.5, 6.2 + 1.35 * diff)

    return score


# Chọn hành động môn học theo chính sách epsilon-greedy.
def choose_action(Q, state, epsilon=EPSILON):
    if random.uniform(0, 1) < epsilon:
        return random.randint(0, NUM_ACTIONS - 1)   
    else:
        return int(np.argmax(Q[state, :]))          


def take_action(gpa, action):
    course = COURSES[action]
    difficulty = course["difficulty"]
    state = get_state(gpa)

    # Điểm dự đoán có thêm nhiễu ngẫu nhiên nhỏ để giống môi trường thực tế
    expected_score = get_expected_score(gpa, difficulty)
    score = expected_score + np.random.normal(0, 0.45)
    score = float(np.clip(score, 0.0, 10.0))

    # Tính phần thưởng 
    if score >= 8.5:
        reward = 10
    elif score >= 7.5:
        reward = 7
    elif score >= 6.5:
        reward = 4
    elif score >= 5.0:
        reward = 1
    else:
        reward = -8 

    # Cộng thưởng/phạt theo độ phù hợp giữa năng lực và độ khó 
    if state == 0:  
        if difficulty == 1:
            reward += 6
        elif difficulty == 2:
            reward -= 2
        else:
            reward -= 8
    elif state == 1:  
        if difficulty == 1:
            reward += 5
        elif difficulty == 2:
            reward += 3
        else:
            reward -= 6
    elif state == 2: 
        if difficulty == 2:
            reward += 7
        elif difficulty == 1:
            reward += 0
        else:
            reward -= 3
    elif state == 3: 
        if difficulty == 3:
            reward += 8
        elif difficulty == 2:
            reward += 4
        else:
            reward -= 2
    else:  
        if difficulty == 3:
            reward += 10
        elif difficulty == 2:
            reward += 2
        else:
            reward -= 4

    # Cập nhật GPA mới lấy trung bình có trọng số với điểm môn mới
    new_gpa = float(np.clip(0.8 * gpa + 0.2 * score, 0.0, 10.0))
    new_state = get_state(new_gpa)

    return new_gpa, new_state, round(score, 2), reward

# Huấn luyện Agent Q-learning trên môi trường mô phỏng
def train_q_learning(
    num_episodes=NUM_EPISODES,
    alpha=ALPHA,
    gamma=GAMMA,
    epsilon=EPSILON,
    save_path=Q_TABLE_PATH,
    seed=42,
):
    random.seed(seed)
    np.random.seed(seed)

    Q = np.zeros((NUM_STATES, NUM_ACTIONS))
    episode_rewards = []

    for episode in range(num_episodes):
        # Khởi tạo ngẫu nhiên 1 sinh viên có GPA từ 3.0 đến 9.8
        gpa = random.uniform(3.0, 9.8)
        state = get_state(gpa)
        total_reward = 0
        max_delta = 0

        for _ in range(STEPS_PER_EPISODE):
            action = choose_action(Q, state, epsilon)
            new_gpa, new_state, score, reward = take_action(gpa, action)

            # Lưu giá trị cũ để theo dõi 
            old_value = Q[state, action]

            # Công thức cập nhật Q-table 
            best_next_action = np.argmax(Q[new_state, :])
            Q[state, action] = Q[state, action] + alpha * (
                reward + gamma * Q[new_state, best_next_action] - Q[state, action]
            )

            delta = abs(old_value - Q[state, action])
            max_delta = max(max_delta, delta)

            gpa = new_gpa
            state = new_state
            total_reward += reward

        episode_rewards.append(total_reward)

        # Kiểm tra hội tụ 
        if episode >= 500 and max_delta < TOLERANCE:
            print(f"Q-table hội tụ sau {episode + 1} episode.")
            break

    if save_path:
        np.save(save_path, Q)

    return Q, episode_rewards

# Tải bảng Q đã huấn luyện sẵn, nếu chưa có thì huấn luyện mới.
def load_or_train_q_table(save_path=Q_TABLE_PATH):
    if os.path.exists(save_path):
        Q = np.load(save_path)
        if Q.shape == (NUM_STATES, NUM_ACTIONS):
            return Q
    Q, _ = train_q_learning(save_path=save_path)
    return Q

#  Dùng bảng Q đã học để tư vấn môn học cho sinh viên dựa trên GPA.
def advise_courses(gpa, Q, top_k=3):
    state = get_state(gpa)
    q_values = Q[state, :]

    # Sắp xếp chỉ số môn theo giá trị Q giảm dần
    ranked_indices = np.argsort(q_values)[::-1]

    recommendations = []
    for rank, idx in enumerate(ranked_indices, start=1):
        course = COURSES[idx]
        predicted_score = round(get_expected_score(gpa, course["difficulty"]), 1)
        # Ước lượng đơn giản khả năng đạt điểm tốt
        if predicted_score >= 8.5:
            chance_label = "Rất cao"
        elif predicted_score >= 7.5:
            chance_label = "Cao"
        elif predicted_score >= 6.5:
            chance_label = "Trung bình"
        elif predicted_score >= 5.0:
            chance_label = "Thấp"
        else:
            chance_label = "Rất thấp"

        recommendations.append({
            "rank": rank,
            "code": course["code"],
            "name": course["name"],
            "credits": course["credits"],
            "level": course["level"],
            "q_value": round(float(q_values[idx]), 2),
            "predicted_score": predicted_score,
            "chance": chance_label,
        })

    return {
        "gpa": round(float(gpa), 2),
        "state_index": state,
        "state_name": STATE_NAMES[state],
        "top_courses": recommendations[:top_k],
        "all_courses": recommendations,
    }

# Vẽ biểu đồ tổng phần thưởng 
def plot_training_rewards(episode_rewards):
    plt.figure(figsize=(8, 4))
    plt.plot(episode_rewards, alpha=0.3, label="Reward từng episode")

    # Vẽ đường trung bình trượt cho dễ nhìn xu hướng hội tụ
    window = 50
    if len(episode_rewards) >= window:
        moving_avg = np.convolve(episode_rewards, np.ones(window) / window, mode="valid")
        plt.plot(range(window - 1, len(episode_rewards)), moving_avg, color="red", linewidth=2, label=f"Trung bình trượt ({window} ep)")

    plt.xlabel("Episode")
    plt.ylabel("Tổng phần thưởng (Total Reward)")
    plt.title("Quá trình huấn luyện Q-Learning tư vấn chọn môn học")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()




def main():
    print("Đang huấn luyện Agent Q-learning...")
    Q, rewards = train_q_learning()

    print("\nBảng Q sau khi huấn luyện (Hàng: Trạng thái GPA | Cột: Môn học):")
    header = "Trạng thái".ljust(24) + "".join(c["code"].rjust(9) for c in COURSES)
    print(header)
    print("-" * len(header))
    for s in range(NUM_STATES):
        row = STATE_NAMES[s].ljust(24) + "".join(f"{Q[s, a]:9.2f}" for a in range(NUM_ACTIONS))
        print(row)

    print("\nChính sách tối ưu cho từng mức năng lực:")
    for sample_gpa in [4.2, 5.8, 6.9, 7.9, 9.1]:
        result = advise_courses(sample_gpa, Q, top_k=2)
        top = result["top_courses"][0]
        print(
            f"GPA {result['gpa']} [{result['state_name']}] -> "
            f"Nên chọn: {top['code']} - {top['name']} "
            f"(Độ khó: {top['level']}, Điểm dự đoán: {top['predicted_score']}, Q={top['q_value']})"
        )

    print(f"\nĐã lưu bảng Q tại: {Q_TABLE_PATH}")
    plot_training_rewards(rewards)


if __name__ == "__main__":
    main()
