"""定时任务调度器"""
import schedule
import time
from typing import Callable


class Scheduler:
    """定时任务调度器"""

    def __init__(self, interval_minutes: int = 60):
        self.interval_minutes = interval_minutes
        self._job = None

    def set_task(self, task: Callable):
        """设置定时执行的任务"""
        self._job = schedule.every(self.interval_minutes).minutes.do(task)

    def run_once(self, task: Callable):
        """立即执行一次任务"""
        task()

    def start(self):
        """启动调度器"""
        print(f"调度器已启动，每 {self.interval_minutes} 分钟检查一次")
        while True:
            schedule.run_pending()
            time.sleep(1)

    def stop(self):
        """停止调度器"""
        if self._job:
            schedule.cancel_job(self._job)
