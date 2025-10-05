from flask import Flask, jsonify
import time, os, random

app = Flask(__name__)

@app.route('/compute')
def compute():
    total = 0
    for i in range(1, 5000000):
        total += i
    return jsonify({"total": total})

@app.route('/memory')
def memory_task():
    data = [random.random() for _ in range(10**7)]
    time.sleep(2)
    return jsonify({"message": "Memory task complete", "size": len(data)})

@app.route('/io')
def io_task():
    filename = "test_io.txt"
    with open(filename, "w") as f:
        for i in range(100000):
            f.write(f"Line {i}\n")
    time.sleep(1)
    with open(filename, "r") as f:
        lines = f.readlines()
    os.remove(filename)
    return jsonify({"message": "I/O task complete", "lines": len(lines)})

@app.route('/')
def home():
    return jsonify({"message": "Hello! Use /compute, /memory, /io for testing"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
