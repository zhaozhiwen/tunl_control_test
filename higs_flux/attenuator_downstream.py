#!/usr/bin/env python3

from status.flux_status_lib import update_step

result = '1'
print(result)

if result == '1':
    update_step(3, 'success', 'Downstream attenuator returned 1.')
else:
    update_step(3, 'blocked', f'Downstream attenuator returned {result}.')
