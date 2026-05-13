"""计时器核心模块"""
import time
from enum import Enum, auto
from typing import Callable, Optional
from config import get_config


class TimerState(Enum):
    """计时器状态"""
    IDLE = auto()
    RUNNING = auto()
    PAUSED = auto()


class TimerPhase(Enum):
    """计时阶段"""
    WORK = "工作"
    SHORT_BREAK = "短休息"
    LONG_BREAK = "长休息"


class PomodoroTimer:
    """番茄钟计时器"""

    def __init__(self):
        self.config = get_config()
        self.state = TimerState.IDLE
        self.phase = TimerPhase.WORK
        self.remaining_seconds = self.config.work_duration * 60
        self.completed_pomodoros = 0
        self._start_time: Optional[float] = None
        self._pause_remaining: int = 0
        self._on_tick: Optional[Callable[[int], None]] = None
        self._on_complete: Optional[Callable[[TimerPhase], None]] = None
        self._on_phase_change: Optional[Callable[[TimerPhase], None]] = None

    def set_callbacks(self, on_tick: Callable[[int], None] = None,
                      on_complete: Callable[[TimerPhase], None] = None,
                      on_phase_change: Callable[[TimerPhase], None] = None):
        """设置回调函数"""
        self._on_tick = on_tick
        self._on_complete = on_complete
        self._on_phase_change = on_phase_change

    def start(self) -> None:
        """开始计时"""
        if self.state == TimerState.RUNNING:
            return

        if self.state == TimerState.PAUSED:
            self.remaining_seconds = self._pause_remaining
        else:
            self._set_phase_duration()

        self.state = TimerState.RUNNING
        self._run()

    def pause(self) -> None:
        """暂停计时"""
        if self.state == TimerState.RUNNING:
            self.state = TimerState.PAUSED
            self._pause_remaining = self.remaining_seconds

    def reset(self) -> None:
        """重置计时器"""
        self.state = TimerState.IDLE
        self.phase = TimerPhase.WORK
        self.remaining_seconds = self.config.work_duration * 60
        self._pause_remaining = 0

    def skip(self) -> None:
        """跳过当前阶段"""
        self._next_phase()

    def _run(self) -> None:
        """计时循环"""
        while self.state == TimerState.RUNNING and self.remaining_seconds > 0:
            if self._on_tick:
                self._on_tick(self.remaining_seconds)
            time.sleep(1)
            self.remaining_seconds -= 1

        if self.state == TimerState.RUNNING and self.remaining_seconds <= 0:
            self._on_timer_complete()

    def _on_timer_complete(self) -> None:
        """计时完成处理"""
        if self._on_complete:
            self._on_complete(self.phase)

        if self.phase == TimerPhase.WORK:
            self.completed_pomodoros += 1

        if self.config.auto_start:
            self._next_phase()
            self.start()
        else:
            self.state = TimerState.IDLE

    def _next_phase(self) -> None:
        """切换到下一阶段"""
        if self.phase == TimerPhase.WORK:
            if self.completed_pomodoros > 0 and self.completed_pomodoros % self.config.long_break_interval == 0:
                self.phase = TimerPhase.LONG_BREAK
            else:
                self.phase = TimerPhase.SHORT_BREAK
        else:
            self.phase = TimerPhase.WORK

        self._set_phase_duration()

        if self._on_phase_change:
            self._on_phase_change(self.phase)

    def _set_phase_duration(self) -> None:
        """设置当前阶段的时长"""
        if self.phase == TimerPhase.WORK:
            self.remaining_seconds = self.config.work_duration * 60
        elif self.phase == TimerPhase.SHORT_BREAK:
            self.remaining_seconds = self.config.short_break * 60
        else:
            self.remaining_seconds = self.config.long_break * 60

    def get_phase_duration(self) -> int:
        """获取当前阶段配置的时长（分钟）"""
        if self.phase == TimerPhase.WORK:
            return self.config.work_duration
        elif self.phase == TimerPhase.SHORT_BREAK:
            return self.config.short_break
        return self.config.long_break
