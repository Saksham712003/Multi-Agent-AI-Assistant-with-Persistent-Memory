from flask import Flask, jsonify
import GPUtil

app = Flask(__name__)

def get_gpu_data():
    """Gets GPU information and formats it as a list of dictionaries."""
    try:
        gpus = GPUtil.getGPUs()
        gpu_list = []
        for gpu in gpus:
            gpu_list.append({
                "gpu_id": gpu.id,
                "name": gpu.name,
                "total_memory_mb": gpu.memoryTotal,
                "used_memory_mb": gpu.memoryUsed,
                "free_memory_mb": gpu.memoryFree,
                "memory_usage_percent": gpu.memoryUtil * 100,
                "gpu_utilization_percent": gpu.load * 100,
            })
        return gpu_list
    except Exception as e:
        return {"error": str(e)}

@app.route('/gpu-metrics', methods=['GET'])
def gpu_metrics():
    """API endpoint to return GPU metrics."""
    data = get_gpu_data()
    if isinstance(data, dict) and "error" in data:
        return jsonify(data), 500
    return jsonify(data)

if __name__ == '__main__':
    # Host on 0.0.0.0 to make it accessible from outside the VM
    app.run(host='0.0.0.0', port=5000)      