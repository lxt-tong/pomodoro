"""统计记录模块"""
import json
import os
from datetime import datetime, date
from typing import Dict, List
from dataclasses import dataclass, asdict


@dataclass
class DailyStats:
    """每日统计"""
    date: str
    pomodoros: int = 0
    work_minutes: int = 0


class StatsManager:
    """统计管理器"""

    def __init__(self):
        self.daily_stats: Dict[str, DailyStats] = {}
        self._data_file = self._get_data_path()
        self.load()

    def _get_data_path(self) -> str:
        """获取数据文件路径"""
        app_data = os.environ.get('APPDATA', os.path.expanduser('~'))
        data_dir = os.path.join(app_data, 'pomodoro')
        os.makedirs(data_dir, exist_ok=True)
        return os.path.join(data_dir, 'stats.json')

    def load(self) -> None:
        """从文件加载统计"""
        if os.path.exists(self._data_file):
            try:
                with open(self._data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.daily_stats = {
                        k: DailyStats(**v) for k, v in data.get('daily', {}).items()
                    }
            except (json.JSONDecodeError, IOError):
                pass

    def save(self) -> None:
        """保存统计到文件"""
        try:
            with open(self._data_file, 'w', encoding='utf-8') as f:
                data = {
                    'daily': {k: asdict(v) for k, v in self.daily_stats.items()}
                }
                json.dump(data, f, indent=2)
        except IOError:
            pass

    def add_pomodoro(self, work_minutes: int) -> None:
        """记录一个完成的番茄"""
        today = date.today().isoformat()
        if today not in self.daily_stats:
            self.daily_stats[today] = DailyStats(date=today)

        self.daily_stats[today].pomodoros += 1
        self.daily_stats[today].work_minutes += work_minutes
        self.save()

    def get_today_stats(self) -> DailyStats:
        """获取今日统计"""
        today = date.today().isoformat()
        if today not in self.daily_stats:
            self.daily_stats[today] = DailyStats(date=today)
        return self.daily_stats[today]

    def get_week_stats(self) -> List[DailyStats]:
        """获取本周统计"""
        today = date.today()
        week_start = today.replace(day=today.day - today.weekday())
        stats = []
        for i in range(7):
            day = (week_start.replace(day=week_start.day + i)).isoformat()
            if day in self.daily_stats:
                stats.append(self.daily_stats[day])
            else:
                stats.append(DailyStats(date=day))
        return stats

    def get_total_pomodoros(self) -> int:
        """获取总番茄数"""
        return sum(s.pomodoros for s in self.daily_stats.values())
