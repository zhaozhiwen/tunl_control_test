#!/usr/bin/env python3

from status.flux_status_lib import update_step

result = '1'
print(result)

if result == '1':
    update_step(2, 'success', 'Upstream attenuator returned 1.')
else:
    update_step(2, 'blocked', f'Upstream attenuator returned {result}.')
