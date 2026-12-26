import time

def utilization(cpu_start, cpu_end, wall_start, wall_end):
    if wall_end <= wall_start:
        raise ValueError('Positive interval required')
    return round(100 * (cpu_end - cpu_start) / (wall_end - wall_start), 2)

def sample(work):
    wall = time.perf_counter_ns()
    cpu = time.process_time_ns()
    result = work()
    end_cpu, end_wall = (time.process_time_ns(), time.perf_counter_ns())
    percent = utilization(cpu, end_cpu, wall, end_wall) if end_wall > wall else 0.0
    return {'cpu_percent': percent, 'result': result}
if __name__ == '__main__':
    print(sample(lambda: sum((i * i for i in range(100000)))))
