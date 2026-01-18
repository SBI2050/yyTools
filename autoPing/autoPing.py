import subprocess
import time
import platform
import sys
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# 判断操作系统
OS_TYPE = platform.system().lower()

# 线程池最大并发数（可根据需要调整）
MAX_WORKERS = 50

def ping_ip(ip, timeout=2):
    """
    Ping 一个 IP 地址，返回是否成功和输出信息
    """
    try:
        if OS_TYPE == "windows":
            cmd = ["ping", "-n", "1", "-w", str(timeout * 1000), ip]
        else:
            cmd = ["ping", "-c", "1", "-W", str(timeout), ip]

        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout + 1
        )

        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            for line in lines:
                if "time=" in line:
                    start = line.find("time=") + 5
                    end = line.find("ms", start)
                    if end != -1:
                        rtt = line[start:end].strip()
                        return True, f"time={rtt}ms"
            return True, "reply ok"
        else:
            return False, "no response"
    except Exception as e:
        return False, str(e)

def load_ips(filename):
    """
    从文件加载 IP 列表
    """
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            ips = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        return ips
    except FileNotFoundError:
        print(f"❌ 文件 {filename} 未找到，请确保它存在。")
        sys.exit(1)

def ping_single(ip, timestamp):
    """
    单次 ping 一个 IP 并打印结果
    """
    success, msg = ping_ip(ip)
    status = "✔️ 成功" if success else "❌ 失败"
    print(f"[{timestamp}] {ip:15} | {status} | {msg}")

def ping_all_ips_concurrent(ips):
    """
    并发地 ping 所有 IP 一次
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    max_workers = min(len(ips), MAX_WORKERS)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 提交所有任务
        future_to_ip = {executor.submit(ping_single, ip, timestamp): ip for ip in ips}
        # 等待完成（不需要处理返回值，已直接打印）
        for future in as_completed(future_to_ip):
            pass  # 结果已在 ping_single 中打印

def main():
    filename = "ips.txt"
    ips = load_ips(filename)
    if not ips:
        print("❌ 没有找到有效的 IP 地址。")
        sys.exit(1)

    print(f"✅ 开始并发持续 ping {len(ips)} 个 IP 地址...")
    print(f"📊 并发线程数: {min(len(ips), MAX_WORKERS)}")
    print("按 Ctrl+C 停止")

    try:
        while True:
            start_time = time.time()
            ping_all_ips_concurrent(ips)
            print("-" * 60)

            # 控制每轮间隔约 1 秒（减去 ping 耗时）
            elapsed = time.time() - start_time
            if elapsed < 1.0:
                time.sleep(1.0 - elapsed)
    except KeyboardInterrupt:
        print("\n👋 已停止 ping 操作。")
        sys.exit(0)

if __name__ == "__main__":
    main()