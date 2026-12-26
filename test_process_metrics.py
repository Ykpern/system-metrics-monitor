from process_metrics import utilization, sample
assert utilization(0, 1, 0, 2) == 50
assert sample(lambda: 5)['result'] == 5
print('Metrics tests passed')
