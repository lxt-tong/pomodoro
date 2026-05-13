"""番茄钟应用入口"""
from gui import PomodoroApp


def main():
    """主函数"""
    app = PomodoroApp()
    app.run()


if __name__ == "__main__":
    main()
