import subprocess
import psutil
import docker
import requests
import time
import csv
import json
import matplotlib.pyplot as plt

# ----------------- RESOURCE USAGE -----------------
def measure_resource_usage(interval=5):
    cpu_usage, mem_usage = [], []
    for _ in range(interval):
        cpu_usage.append(psutil.cpu_percent(interval=1))
        mem_usage.append(psutil.virtual_memory().used / (1024*1024))
    return sum(cpu_usage)/len(cpu_usage), sum(mem_usage)/len(mem_usage)

def measure_docker_resource_usage(container_name, duration=5):
    client = docker.from_env()
    container = client.containers.get(container_name)
    cpu_list, mem_list = [], []

    for _ in range(duration):
        stats = container.stats(stream=False)
        cpu_total = stats["cpu_stats"]["cpu_usage"]["total_usage"]
        precpu_total = stats["precpu_stats"]["cpu_usage"]["total_usage"]
        system_total = stats["cpu_stats"]["system_cpu_usage"]
        precpu_system = stats["precpu_stats"]["system_cpu_usage"]

        cpu_delta = cpu_total - precpu_total
        system_delta = system_total - precpu_system

        num_cpus = len(stats["cpu_stats"]["cpu_usage"].get("percpu_usage", [1]))
        if num_cpus == 0:
            num_cpus = 1

        cpu_percent = (cpu_delta / system_delta) * num_cpus * 100 if system_delta > 0 else 0
        mem = stats["memory_stats"]["usage"] / (1024*1024)

        cpu_list.append(cpu_percent)
        mem_list.append(mem)
        time.sleep(1)

    return sum(cpu_list)/len(cpu_list), sum(mem_list)/len(mem_list)

# ----------------- RESPONSE TIME -----------------
def measure_response_time(url, num_requests=5):
    times = []
    for _ in range(num_requests):
        start = time.time()
        try:
            requests.get(url)
        except:
            continue
        times.append(time.time() - start)
    return sum(times)/len(times) if times else None

# ----------------- COLLECT DATA -----------------
endpoints = ["/compute", "/memory", "/io"]
results = {"direct": {}, "docker": {}}

# Host system metrics
cpu_direct, mem_direct = measure_resource_usage()
results["direct"]["cpu"] = round(cpu_direct, 2)
results["direct"]["memory"] = round(mem_direct, 2)
results["direct"]["responses"] = {}
for ep in endpoints:
    url = f"http://localhost:5000{ep}"
    avg_resp = measure_response_time(url)
    results["direct"]["responses"][ep] = round(avg_resp, 4) if avg_resp else "Error"

# Docker container metrics
cpu_docker, mem_docker = measure_docker_resource_usage("flask_app_container")
results["docker"]["cpu"] = round(cpu_docker, 2)
results["docker"]["memory"] = round(mem_docker, 2)
results["docker"]["responses"] = {}
for ep in endpoints:
    url = f"http://localhost:5001{ep}"
    avg_resp = measure_response_time(url)
    results["docker"]["responses"][ep] = round(avg_resp, 4) if avg_resp else "Error"

# ----------------- SAVE CSV -----------------
csv_path = "./deployment_metrics.csv"
with open(csv_path, "w", newline="") as f:
    writer = csv.writer(f)
    header = ["Deployment", "CPU%", "Memory(MB)"] + [f"{ep}_Resp(s)" for ep in endpoints]
    writer.writerow(header)
    for key in results:
        row = [key, results[key]["cpu"], results[key]["memory"]] + [results[key]["responses"][ep] for ep in endpoints]
        writer.writerow(row)

# ----------------- SAVE JSON -----------------
json_path = "./deployment_metrics.json"
with open(json_path, "w") as f:
    json.dump(results, f, indent=4)

print(f"Metrics collected and saved to:\nCSV → {csv_path}\nJSON → {json_path}")

# ----------------- PLOTTING -----------------
# CPU and Memory comparison
deployments = ["direct", "docker"]
cpu_vals = [results[d]["cpu"] for d in deployments]
mem_vals = [results[d]["memory"] for d in deployments]

plt.figure(figsize=(10,5))
plt.subplot(1,2,1)
plt.bar(deployments, cpu_vals, color=["skyblue","orange"])
plt.ylabel("CPU Usage (%)")
plt.title("CPU Usage Comparison")

plt.subplot(1,2,2)
plt.bar(deployments, mem_vals, color=["skyblue","orange"])
plt.ylabel("Memory Usage (MB)")
plt.title("Memory Usage Comparison")

plt.tight_layout()
plt.show()

# Response time per endpoint
for ep in endpoints:
    plt.figure()
    resp_vals = [results[d]["responses"][ep] if results[d]["responses"][ep] != "Error" else 0 for d in deployments]
    plt.bar(deployments, resp_vals, color=["skyblue","orange"])
    plt.ylabel("Response Time (s)")
    plt.title(f"Response Time for {ep}")
    plt.show()
