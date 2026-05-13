"""GUI界面模块"""
import tkinter as tk
from tkinter import ttk, messagebox
import threading
from typing import Optional
from timer import PomodoroTimer, TimerState, TimerPhase
from task_manager import TaskManager, Task
from stats import StatsManager
from config import get_config
from utils import play_sound_async, create_tray_icon


class PomodoroApp:
    """番茄钟应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("番茄钟")
        self.root.geometry("400x600")
        self.root.resizable(False, False)

        self.timer = PomodoroTimer()
        self.task_manager = TaskManager()
        self.stats_manager = StatsManager()
        self.config = get_config()

        self.current_task: Optional[Task] = None
        self.tray_icon = None
        self._running = True

        self._setup_ui()
        self._setup_timer_callbacks()
        self._setup_tray()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_ui(self) -> None:
        """设置界面"""
        style = ttk.Style()
        style.configure('Timer.TLabel', font=('Arial', 48, 'bold'))
        style.configure('Phase.TLabel', font=('Arial', 14))
        style.configure('Stats.TLabel', font=('Arial', 10))

        # 计时器区域
        timer_frame = ttk.Frame(self.root, padding=20)
        timer_frame.pack(fill='x')

        self.phase_label = ttk.Label(timer_frame, text="工作", style='Phase.TLabel')
        self.phase_label.pack()

        self.timer_label = ttk.Label(timer_frame, text="25:00", style='Timer.TLabel')
        self.timer_label.pack(pady=10)

        # 控制按钮
        btn_frame = ttk.Frame(timer_frame)
        btn_frame.pack(pady=10)

        self.start_btn = ttk.Button(btn_frame, text="开始", command=self._start_timer, width=10)
        self.start_btn.pack(side='left', padx=5)

        self.pause_btn = ttk.Button(btn_frame, text="暂停", command=self._pause_timer, width=10, state='disabled')
        self.pause_btn.pack(side='left', padx=5)

        self.reset_btn = ttk.Button(btn_frame, text="重置", command=self._reset_timer, width=10)
        self.reset_btn.pack(side='left', padx=5)

        self.skip_btn = ttk.Button(btn_frame, text="跳过", command=self._skip_phase, width=10)
        self.skip_btn.pack(side='left', padx=5)

        # 当前任务显示
        self.task_label = ttk.Label(timer_frame, text="当前任务: 无", font=('Arial', 11))
        self.task_label.pack(pady=5)

        # 统计显示
        stats_frame = ttk.LabelFrame(self.root, text="今日统计", padding=10)
        stats_frame.pack(fill='x', padx=10, pady=5)

        self.stats_label = ttk.Label(stats_frame, text="番茄: 0 | 专注: 0 分钟", style='Stats.TLabel')
        self.stats_label.pack()
        self._update_stats()

        # 任务列表
        task_frame = ttk.LabelFrame(self.root, text="任务列表", padding=10)
        task_frame.pack(fill='both', expand=True, padx=10, pady=5)

        # 任务输入
        input_frame = ttk.Frame(task_frame)
        input_frame.pack(fill='x', pady=5)

        self.task_entry = ttk.Entry(input_frame, width=30)
        self.task_entry.pack(side='left', padx=5)
        self.task_entry.bind('<Return>', lambda e: self._add_task())

        ttk.Button(input_frame, text="添加", command=self._add_task, width=8).pack(side='left')

        # 任务列表
        list_frame = ttk.Frame(task_frame)
        list_frame.pack(fill='both', expand=True)

        self.task_listbox = tk.Listbox(list_frame, height=8, selectmode='single')
        self.task_listbox.pack(side='left', fill='both', expand=True)
        self.task_listbox.bind('<Double-1>', self._select_task)

        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.task_listbox.yview)
        scrollbar.pack(side='right', fill='y')
        self.task_listbox.config(yscrollcommand=scrollbar.set)

        # 任务操作按钮
        task_btn_frame = ttk.Frame(task_frame)
        task_btn_frame.pack(fill='x', pady=5)

        ttk.Button(task_btn_frame, text="选择", command=self._select_task, width=8).pack(side='left', padx=2)
        ttk.Button(task_btn_frame, text="完成", command=self._complete_task, width=8).pack(side='left', padx=2)
        ttk.Button(task_btn_frame, text="删除", command=self._delete_task, width=8).pack(side='left', padx=2)

        # 设置按钮
        ttk.Button(self.root, text="设置", command=self._show_settings, width=10).pack(pady=10)

        self._refresh_task_list()

    def _setup_timer_callbacks(self) -> None:
        """设置计时器回调"""
        self.timer.set_callbacks(
            on_tick=self._on_timer_tick,
            on_complete=self._on_timer_complete,
            on_phase_change=self._on_phase_change
        )

    def _setup_tray(self) -> None:
        """设置系统托盘"""
        try:
            import pystray
            from pystray import Menu, MenuItem

            icon_image = create_tray_icon()

            def on_show(icon, item):
                self.root.after(0, self._show_window)

            def on_exit(icon, item):
                self._running = False
                icon.stop()
                self.root.after(0, self.root.destroy)

            def on_start(icon, item):
                self.root.after(0, self._start_timer)

            menu = Menu(
                MenuItem("显示", on_show, default=True),
                MenuItem("开始", on_start),
                MenuItem("退出", on_exit)
            )

            self.tray_icon = pystray.Icon("pomodoro", icon_image, "番茄钟", menu)
            threading.Thread(target=self._run_tray, daemon=True).start()
        except ImportError:
            pass

    def _run_tray(self) -> None:
        """运行托盘图标"""
        if self.tray_icon:
            self.tray_icon.run()

    def _show_window(self) -> None:
        """显示窗口"""
        self.root.deiconify()
        self.root.lift()

    def _on_close(self) -> None:
        """关闭窗口"""
        if self.tray_icon:
            self.root.withdraw()
        else:
            self._running = False
            self.root.destroy()

    def _start_timer(self) -> None:
        """开始计时"""
        if self.timer.state != TimerState.RUNNING:
            threading.Thread(target=self.timer.start, daemon=True).start()
            self.start_btn.config(state='disabled')
            self.pause_btn.config(state='normal')

    def _pause_timer(self) -> None:
        """暂停计时"""
        self.timer.pause()
        self.start_btn.config(state='normal')
        self.pause_btn.config(state='disabled')

    def _reset_timer(self) -> None:
        """重置计时器"""
        self.timer.reset()
        self._update_timer_display()
        self.start_btn.config(state='normal')
        self.pause_btn.config(state='disabled')

    def _skip_phase(self) -> None:
        """跳过当前阶段"""
        self.timer.skip()
        self._update_timer_display()

    def _on_timer_tick(self, remaining: int) -> None:
        """计时器tick回调"""
        self.root.after(0, lambda: self.timer_label.config(text=self._format_time(remaining)))

    def _on_timer_complete(self, phase: TimerPhase) -> None:
        """计时完成回调"""
        if self.config.sound_enabled:
            play_sound_async()

        if phase == TimerPhase.WORK:
            self.stats_manager.add_pomodoro(self.config.work_duration)
            if self.current_task:
                self.task_manager.add_pomodoro(self.current_task.id)
            self.root.after(0, self._update_stats)
            self.root.after(0, self._refresh_task_list)

        self.root.after(0, lambda: messagebox.showinfo("提示", f"{phase.value}完成！"))

    def _on_phase_change(self, phase: TimerPhase) -> None:
        """阶段改变回调"""
        self.root.after(0, lambda: self.phase_label.config(text=phase.value))
        self.root.after(0, self._update_timer_display)

    def _update_timer_display(self) -> None:
        """更新计时器显示"""
        self.timer_label.config(text=self._format_time(self.timer.remaining_seconds))
        self.phase_label.config(text=self.timer.phase.value)

    def _update_stats(self) -> None:
        """更新统计显示"""
        stats = self.stats_manager.get_today_stats()
        self.stats_label.config(text=f"番茄: {stats.pomodoros} | 专注: {stats.work_minutes} 分钟")

    def _format_time(self, seconds: int) -> str:
        """格式化时间"""
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"

    def _add_task(self) -> None:
        """添加任务"""
        title = self.task_entry.get().strip()
        if title:
            self.task_manager.add_task(title)
            self.task_entry.delete(0, tk.END)
            self._refresh_task_list()

    def _select_task(self, event=None) -> None:
        """选择当前任务"""
        selection = self.task_listbox.curselection()
        if selection:
            idx = selection[0]
            tasks = self.task_manager.get_active_tasks()
            if idx < len(tasks):
                self.current_task = tasks[idx]
                self.task_label.config(text=f"当前任务: {self.current_task.title}")

    def _complete_task(self) -> None:
        """完成任务"""
        selection = self.task_listbox.curselection()
        if selection:
            idx = selection[0]
            tasks = self.task_manager.get_active_tasks()
            if idx < len(tasks):
                self.task_manager.complete_task(tasks[idx].id)
                if self.current_task and self.current_task.id == tasks[idx].id:
                    self.current_task = None
                    self.task_label.config(text="当前任务: 无")
                self._refresh_task_list()

    def _delete_task(self) -> None:
        """删除任务"""
        selection = self.task_listbox.curselection()
        if selection:
            idx = selection[0]
            tasks = self.task_manager.get_active_tasks()
            if idx < len(tasks):
                if self.current_task and self.current_task.id == tasks[idx].id:
                    self.current_task = None
                    self.task_label.config(text="当前任务: 无")
                self.task_manager.delete_task(tasks[idx].id)
                self._refresh_task_list()

    def _refresh_task_list(self) -> None:
        """刷新任务列表"""
        self.task_listbox.delete(0, tk.END)
        for task in self.task_manager.get_active_tasks():
            self.task_listbox.insert(tk.END, f"[{task.pomodoros}🍅] {task.title}")

    def _show_settings(self) -> None:
        """显示设置窗口"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("设置")
        settings_window.geometry("300x250")
        settings_window.resizable(False, False)
        settings_window.transient(self.root)
        settings_window.grab_set()

        frame = ttk.Frame(settings_window, padding=20)
        frame.pack(fill='both', expand=True)

        # 工作时长
        ttk.Label(frame, text="工作时长 (分钟):").grid(row=0, column=0, sticky='w', pady=5)
        work_var = tk.IntVar(value=self.config.work_duration)
        ttk.Spinbox(frame, from_=1, to=60, textvariable=work_var, width=10).grid(row=0, column=1, pady=5)

        # 短休息
        ttk.Label(frame, text="短休息 (分钟):").grid(row=1, column=0, sticky='w', pady=5)
        short_var = tk.IntVar(value=self.config.short_break)
        ttk.Spinbox(frame, from_=1, to=30, textvariable=short_var, width=10).grid(row=1, column=1, pady=5)

        # 长休息
        ttk.Label(frame, text="长休息 (分钟):").grid(row=2, column=0, sticky='w', pady=5)
        long_var = tk.IntVar(value=self.config.long_break)
        ttk.Spinbox(frame, from_=1, to=60, textvariable=long_var, width=10).grid(row=2, column=1, pady=5)

        # 长休息间隔
        ttk.Label(frame, text="长休息间隔 (番茄数):").grid(row=3, column=0, sticky='w', pady=5)
        interval_var = tk.IntVar(value=self.config.long_break_interval)
        ttk.Spinbox(frame, from_=1, to=10, textvariable=interval_var, width=10).grid(row=3, column=1, pady=5)

        # 声音开关
        sound_var = tk.BooleanVar(value=self.config.sound_enabled)
        ttk.Checkbutton(frame, text="启用声音提醒", variable=sound_var).grid(row=4, column=0, columnspan=2, pady=5)

        # 自动开始
        auto_var = tk.BooleanVar(value=self.config.auto_start)
        ttk.Checkbutton(frame, text="自动开始下一阶段", variable=auto_var).grid(row=5, column=0, columnspan=2, pady=5)

        def save_settings():
            self.config.work_duration = work_var.get()
            self.config.short_break = short_var.get()
            self.config.long_break = long_var.get()
            self.config.long_break_interval = interval_var.get()
            self.config.sound_enabled = sound_var.get()
            self.config.auto_start = auto_var.get()
            self.config.save()
            self._update_timer_display()
            settings_window.destroy()

        ttk.Button(frame, text="保存", command=save_settings).grid(row=6, column=0, columnspan=2, pady=20)

    def run(self) -> None:
        """运行应用"""
        self.root.mainloop()
