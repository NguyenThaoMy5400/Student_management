import tkinter as tk
from tkinter import ttk, messagebox

from q_learning_advisor import (
    COURSES,
    SAMPLE_STUDENTS,
    STATE_NAMES,
    advise_courses,
    get_state,
    load_or_train_q_table,
    plot_training_rewards,
    train_q_learning,
)


class CourseAdvisorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Demo Reinforcement Learning - Tư vấn chọn môn học (Q-Learning)")
        self.root.geometry("820x620")
        self.root.minsize(760, 560)

        # Tải bảng Q đã huấn luyện sẵn 
        self.Q = load_or_train_q_table()
        self.last_rewards = None

        self._build_ui()
        #  tư vấn cho sinh viên đầu tiên khi mở app
        self.student_combo.current(0)
        self.on_select_student()

    def _build_ui(self):
        header = tk.Frame(self.root, padx=14, pady=10)
        header.pack(fill="x")
        tk.Label(
            header,
            text="TƯ VẤN CHỌN MÔN HỌC BẰNG Q-LEARNING",
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")

        # Khung chọn sinh viên
        input_frame = ttk.LabelFrame(self.root, text=" 1. Thông tin sinh viên ", padding=12)
        input_frame.pack(fill="x", padx=14, pady=(12, 6))

        ttk.Label(input_frame, text="Chọn sinh viên:").grid(row=0, column=0, sticky="w", padx=(0, 8))
        student_labels = [
            f"{sv['code']} - {sv['name']} (GPA: {sv['gpa']})"
            for sv in SAMPLE_STUDENTS
        ]
        self.student_combo = ttk.Combobox(
            input_frame,
            values=student_labels,
            state="readonly",
            width=45,
        )
        self.student_combo.grid(row=0, column=1, sticky="w", padx=(0, 16))
        self.student_combo.bind("<<ComboboxSelected>>", lambda e: self.on_select_student())

        ttk.Button(input_frame, text="Tư vấn môn học", command=self.on_advise).grid(row=0, column=2, sticky="e")

        # Hiển thị trạng thái hiện tại
        self.state_label = tk.Label(
            input_frame,
            text="Trạng thái năng lực: --",
            font=("Segoe UI", 9, "bold"),
        )
        self.state_label.grid(row=1, column=0, columnspan=3, sticky="w", pady=(10, 0))

        # Khung kết quả tư vấn
        result_frame = ttk.LabelFrame(self.root, text=" 2. Kết quả tư vấn môn học ", padding=10)
        result_frame.pack(fill="both", expand=True, padx=14, pady=6)

        columns = ("rank", "code", "name", "level", "credits", "score", "chance", "q_value")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=7)

        headings = {
            "rank": ("Hạng", 50, "center"),
            "code": ("Mã môn", 80, "center"),
            "name": ("Tên môn học", 220, "w"),
            "level": ("Độ khó", 90, "center"),
            "credits": ("Tín chỉ", 60, "center"),
            "score": ("Điểm dự đoán", 95, "center"),
            "chance": ("Khả năng điểm cao", 120, "center"),
            "q_value": ("Q-value", 80, "center"),
        }
        for col, (title, width, anchor) in headings.items():
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor=anchor)

        self.tree.tag_configure("top", background="#e6e6e6", font=("Segoe UI", 9, "bold"))
        self.tree.pack(fill="both", expand=True)

        # Khung xem bảng Q
        q_frame = ttk.LabelFrame(self.root, text=" 3. Bảng Q-table hiện tại ", padding=8)
        q_frame.pack(fill="x", padx=14, pady=6)

        q_cols = ["state"] + [c["code"] for c in COURSES]
        self.q_tree = ttk.Treeview(q_frame, columns=q_cols, show="headings", height=5)
        self.q_tree.heading("state", text="Trạng thái GPA")
        self.q_tree.column("state", width=180, anchor="w")
        for c in COURSES:
            self.q_tree.heading(c["code"], text=c["code"])
            self.q_tree.column(c["code"], width=85, anchor="center")
        self.q_tree.tag_configure("active_state", background="#e6e6e6", font=("Segoe UI", 9, "bold"))
        self.q_tree.pack(fill="x")

        # Thanh nút chức năng 
        btn_frame = tk.Frame(self.root, padx=14, pady=10)
        btn_frame.pack(fill="x")
        ttk.Button(btn_frame, text="Huấn luyện lại Agent", command=self.on_retrain).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text="Xem biểu đồ hội tụ", command=self.on_show_plot).pack(side="left")
        ttk.Button(btn_frame, text="Thoát", command=self.root.destroy).pack(side="right")

    def on_select_student(self):
        self.on_advise()

    def on_advise(self):
        idx = self.student_combo.current()
        if idx < 0:
            messagebox.showwarning("Chưa chọn sinh viên", "Vui lòng chọn một sinh viên trong danh sách.")
            return

        gpa = float(SAMPLE_STUDENTS[idx]["gpa"])

        result = advise_courses(gpa, self.Q, top_k=3)
        self.state_label.config(
            text=f"Trạng thái năng lực: [State {result['state_index']}] {result['state_name']}  |  GPA = {result['gpa']}"
        )

        # bảng kết quả tư vấn
        for row in self.tree.get_children():
            self.tree.delete(row)

        for item in result["all_courses"]:
            tag = ("top",) if item["rank"] <= 2 else ()
            self.tree.insert(
                "",
                "end",
                values=(
                    f"#{item['rank']}",
                    item["code"],
                    item["name"],
                    item["level"],
                    item["credits"],
                    f"{item['predicted_score']:.1f}",
                    item["chance"],
                    f"{item['q_value']:.2f}",
                ),
                tags=tag,
            )

        # Cập nhật bảng Q 
        self._refresh_q_table(active_state=result["state_index"])

    def _refresh_q_table(self, active_state=None):
        for row in self.q_tree.get_children():
            self.q_tree.delete(row)

        for s in range(len(STATE_NAMES)):
            vals = [f"S{s}: {STATE_NAMES[s]}"] + [f"{self.Q[s, a]:.2f}" for a in range(len(COURSES))]
            tag = ("active_state",) if s == active_state else ()
            self.q_tree.insert("", "end", values=vals, tags=tag)

    def on_retrain(self):
        self.Q, self.last_rewards = train_q_learning()
        self.on_advise()
        messagebox.showinfo("Hoàn tất", "Đã huấn luyện lại Agent Q-learning và cập nhật bảng Q thành công!")

    def on_show_plot(self):
        if self.last_rewards is None:
            self.Q, self.last_rewards = train_q_learning()
        plot_training_rewards(self.last_rewards)


def main():
    root = tk.Tk()
    app = CourseAdvisorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
