"""Analyze process metrics across time intervals, detect CPU threshold breaches, and report duration-weighted utilization and peak usage."""
from app import utilization

def run(data):
    rows = []
    total_cpu = total_wall = 0
    for sample in data['intervals']:
        cpu = sample['cpu_delta']
        wall = sample['wall_delta']
        if cpu < 0 or wall <= 0:
            raise ValueError('Invalid interval')
        pct = utilization(0, cpu, 0, wall)
        rows.append({'id': sample['id'], 'cpu_percent': pct, 'above_threshold': pct >= data['threshold']})
        total_cpu += cpu
        total_wall += wall
    return {'intervals': rows, 'weighted_percent': utilization(0, total_cpu, 0, total_wall) if total_wall else None, 'peak': max((r['cpu_percent'] for r in rows), default=0), 'breaches': [r['id'] for r in rows if r['above_threshold']]}
