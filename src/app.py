import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import matplotlib
matplotlib.use("TkAgg")  # Must set before importing plotter
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import pandas as pd

from src.data_loader import load_excel, MissingColumnsError
from src.weekly_stats import compute_weekly, ranksum_pvalue
from src.plotter import make_figure, survey_week_present
from src.exporter import save_figure, save_table


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("신빙도조사 주간 QC 그래프")
        self.geometry("1000x800")

        self.load_result = None
        self.weekly = None
        self.current_fig = None

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        self.file_var = tk.StringVar(value="선택된 파일 없음")
        ttk.Button(top, text="엑셀 파일 선택", command=self.pick_file).grid(row=0, column=0, padx=5)
        ttk.Label(top, textvariable=self.file_var).grid(row=0, column=1, columnspan=3, sticky="w")

        ttk.Label(top, text="신빙도 조사일 (YYYY-MM-DD):").grid(row=1, column=0, pady=4, sticky="w")
        self.date_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.date_var, width=15).grid(row=1, column=1, sticky="w")

        ttk.Label(top, text="검사항목:").grid(row=1, column=2)
        self.item_var = tk.StringVar()
        self.item_combo = ttk.Combobox(top, textvariable=self.item_var, state="readonly", width=25)
        self.item_combo.grid(row=1, column=3, padx=5)
        self.item_combo.bind("<<ComboboxSelected>>", lambda e: self.render())

        ttk.Button(top, text="분석 실행", command=self.analyze).grid(row=1, column=4, padx=8)
        ttk.Button(top, text="그래프 저장", command=self.save_graph).grid(row=1, column=5, padx=3)
        ttk.Button(top, text="표 저장(엑셀)", command=self.save_table_dialog).grid(row=1, column=6, padx=3)

        ttk.Label(top, text="마지막 ACCEPTABLE 신빙도 조사일 (YYYY-MM-DD):").grid(
            row=2, column=0, pady=4, sticky="w")
        self.last_acc_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.last_acc_var, width=15).grid(row=2, column=1, sticky="w")

        ttk.Label(top, text="단위(선택):").grid(row=2, column=2)
        self.unit_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.unit_var, width=12).grid(row=2, column=3, sticky="w")

        # 주의사항 (신빙도 조사일 입력칸 아래, 좌상단)
        notice = (
            "⚠ 주의사항\n"
            "1) 데이터 1행(헤더)의 셀 이름은 반드시 '결과일시' - '검사항목' - '검사결과' 로 "
            "이루어져야 합니다. (띄어쓰기 주의)"
        )
        ttk.Label(top, text=notice, foreground="red", justify="left",
                  wraplength=900).grid(row=3, column=0, columnspan=7, sticky="w", pady=(6, 0))

        self.canvas_frame = ttk.Frame(self)
        self.canvas_frame.pack(fill="both", expand=True)
        self.canvas = None

        self.table_frame = ttk.Frame(self, padding=5)
        self.table_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            self.table_frame,
            columns=("week_start", "week_end", "median", "mean", "n"),
            show="headings", height=8,
        )
        for c, t in [("week_start", "주 시작일"), ("week_end", "주 종료일"),
                     ("median", "median"), ("mean", "mean"), ("n", "n")]:
            self.tree.heading(c, text=t)
            self.tree.column(c, width=120, anchor="center")
        self.tree.pack(fill="both", expand=True)

    def pick_file(self):
        path = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xls")])
        if not path:
            return
        try:
            self.load_result = load_excel(path)
        except MissingColumnsError as e:
            messagebox.showerror("열 누락", f"필수 열이 없습니다: {', '.join(e.missing)}")
            return
        except Exception as e:
            messagebox.showerror("파일 오류", str(e))
            return
        # Reset stale analysis and UI state from previous file
        self.weekly = None
        if self.current_fig is not None:
            plt.close(self.current_fig)
            self.current_fig = None
        if self.canvas:
            self.canvas.get_tk_widget().destroy()
            self.canvas = None
        for row in self.tree.get_children():
            self.tree.delete(row)

        self.file_var.set(path)
        self.item_combo["values"] = self.load_result.items
        if self.load_result.items:
            self.item_combo.current(0)
        msg = f"불러오기 완료. 유효 {len(self.load_result.data)}건"
        if self.load_result.dropped_count:
            msg += f", 제외 {self.load_result.dropped_count}건(비숫자/날짜오류)"
        messagebox.showinfo("불러오기", msg)

    def _parse_date(self, s, label):
        s = s.strip()
        if not s:
            return None
        try:
            return pd.Timestamp(s)
        except Exception:
            messagebox.showwarning("날짜 형식", f"{label} 형식이 올바르지 않습니다. YYYY-MM-DD")
            return None

    def _survey_date(self):
        return self._parse_date(self.date_var.get(), "신빙도 조사일")

    def _last_acceptable_date(self):
        return self._parse_date(self.last_acc_var.get(), "마지막 ACCEPTABLE 신빙도 조사일")

    def analyze(self):
        if self.load_result is None:
            messagebox.showwarning("파일 없음", "먼저 엑셀 파일을 선택하세요.")
            return
        self.weekly = compute_weekly(self.load_result.data)
        self.render()

    def render(self):
        if self.weekly is None or not self.item_var.get():
            return
        item = self.item_var.get()
        survey = self._survey_date()
        last_acc = self._last_acceptable_date()
        if survey is not None and not survey_week_present(self.weekly, item, survey):
            messagebox.showinfo("안내", "신빙도 조사일이 데이터 주 범위 밖이라 화살표는 생략됩니다.")
        if last_acc is not None and not survey_week_present(self.weekly, item, last_acc):
            messagebox.showinfo(
                "안내", "마지막 ACCEPTABLE 조사일이 데이터 주 범위 밖이라 표시/검정은 생략됩니다.")

        # Wilcoxon rank-sum: 두 주의 검사결과 원자료 비교 (p-value)
        pvalue_info = ranksum_pvalue(self.load_result.data, item, survey, last_acc)

        # Close previous figure if present (avoid figure leak)
        if self.current_fig is not None:
            plt.close(self.current_fig)
        try:
            self.current_fig = make_figure(
                self.weekly, item,
                survey_date=survey,
                last_acceptable_date=last_acc,
                pvalue_info=pvalue_info,
                unit=self.unit_var.get(),
            )
        except ValueError as e:
            messagebox.showwarning("데이터 없음", str(e))
            return

        if self.canvas:
            self.canvas.get_tk_widget().destroy()
        self.canvas = FigureCanvasTkAgg(self.current_fig, master=self.canvas_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        for row in self.tree.get_children():
            self.tree.delete(row)
        sub = self.weekly[self.weekly["검사항목"] == item]
        for _, r in sub.iterrows():
            self.tree.insert("", "end", values=(
                r["week_start"].strftime("%Y-%m-%d"),
                r["week_end"].strftime("%Y-%m-%d"),
                f"{r['median']:.2f}", f"{r['mean']:.2f}", int(r["n"]),
            ))

    def save_graph(self):
        if self.current_fig is None:
            messagebox.showwarning("그래프 없음", "먼저 분석을 실행하세요.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png",
                                            filetypes=[("PNG", "*.png")])
        if path:
            save_figure(self.current_fig, path)
            messagebox.showinfo("저장", "그래프를 저장했습니다.")

    def save_table_dialog(self):
        if self.weekly is None:
            messagebox.showwarning("표 없음", "먼저 분석을 실행하세요.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                            filetypes=[("Excel", "*.xlsx")])
        if path:
            save_table(self.weekly, path)
            messagebox.showinfo("저장", "표를 저장했습니다.")


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
