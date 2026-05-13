"""配置管理模块"""
import json
import os
from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Config:
    """应用配置"""
    work_duration: int = 25
    short_break: int = 5
    long_break: int = 15
    long_break_interval: int = 4
    sound_enabled: bool = True
    auto_start: bool = False

    def __post_init__(self):
        self._config_file = self._get_config_path()
        self.load()

    def _get_config_path(self) -> str:
        """获取配置文件路径"""
        app_data = os.environ.get('APPDATA', os.path.expanduser('~'))
        config_dir = os.path.join(app_data, 'pomodoro')
        os.makedirs(config_dir, exist_ok=True)
        return os.path.join(config_dir, 'config.json')

    def load(self) -> None:
        """从文件加载配置"""
        if os.path.exists(self._config_file):
            try:
                with open(self._config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for key, value in data.items():
                        if hasattr(self, key):
                            setattr(self, key, value)
            except (json.JSONDecodeError, IOError):
                pass

    def save(self) -> None:
        """保存配置到文件"""
        try:
            with open(self._config_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(self), f, indent=2)
        except IOError:
            pass

    def reset(self) -> None:
        """重置为默认配置"""
        self.work_duration = 25
        self.short_break = 5
        self.long_break = 15
        self.long_break_interval = 4
        self.sound_enabled = True
        self.auto_start = False
        self.save()


_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置实例"""
    global _config
    if _config is None:
        _config = Config()
    return _config
