"""任务管理模块"""
import json
import os
from dataclasses import dataclass, asdict, field
from typing import List, Optional
from datetime import datetime


@dataclass
class Task:
    """任务"""
    id: int
    title: str
    completed: bool = False
    pomodoros: int = 0
    created_at: str = ""
    completed_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()


class TaskManager:
    """任务管理器"""

    def __init__(self):
        self.tasks: List[Task] = []
        self._next_id = 1
        self._data_file = self._get_data_path()
        self.load()

    def _get_data_path(self) -> str:
        """获取数据文件路径"""
        app_data = os.environ.get('APPDATA', os.path.expanduser('~'))
        data_dir = os.path.join(app_data, 'pomodoro')
        os.makedirs(data_dir, exist_ok=True)
        return os.path.join(data_dir, 'tasks.json')

    def load(self) -> None:
        """从文件加载任务"""
        if os.path.exists(self._data_file):
            try:
                with open(self._data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.tasks = [Task(**t) for t in data.get('tasks', [])]
                    self._next_id = data.get('next_id', 1)
            except (json.JSONDecodeError, IOError):
                pass

    def save(self) -> None:
        """保存任务到文件"""
        try:
            with open(self._data_file, 'w', encoding='utf-8') as f:
                data = {
                    'tasks': [asdict(t) for t in self.tasks],
                    'next_id': self._next_id
                }
                json.dump(data, f, indent=2, ensure_ascii=False)
        except IOError:
            pass

    def add_task(self, title: str) -> Task:
        """添加任务"""
        task = Task(id=self._next_id, title=title)
        self._next_id += 1
        self.tasks.append(task)
        self.save()
        return task

    def delete_task(self, task_id: int) -> bool:
        """删除任务"""
        for i, task in enumerate(self.tasks):
            if task.id == task_id:
                self.tasks.pop(i)
                self.save()
                return True
        return False

    def complete_task(self, task_id: int) -> bool:
        """标记任务完成"""
        for task in self.tasks:
            if task.id == task_id:
                task.completed = True
                task.completed_at = datetime.now().isoformat()
                self.save()
                return True
        return False

    def add_pomodoro(self, task_id: int) -> bool:
        """为任务添加一个番茄"""
        for task in self.tasks:
            if task.id == task_id:
                task.pomodoros += 1
                self.save()
                return True
        return False

    def get_task(self, task_id: int) -> Optional[Task]:
        """获取任务"""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def get_active_tasks(self) -> List[Task]:
        """获取未完成的任务"""
        return [t for t in self.tasks if not t.completed]

    def get_completed_tasks(self) -> List[Task]:
        """获取已完成的任务"""
        return [t for t in self.tasks if t.completed]
