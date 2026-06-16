#!/bin/bash
# 博客监控启动脚本

# 切换到脚本所在目录（即项目根目录）
cd "$(dirname "$0")" || exit 1

# 激活虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "虚拟环境未找到，使用系统 Python"
fi

# 停止已运行的实例
pkill -f "python.*main.py" 2>/dev/null

# 创建日志目录
mkdir -p logs

# 后台运行主程序
nohup python main.py > logs/monitor.log 2>&1 &

echo "博客监控已启动，日志文件: $(pwd)/logs/monitor.log"
