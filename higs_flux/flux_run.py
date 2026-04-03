#!/usr/bin/env python3

from status.flux_status_lib import update_step

update_step(4, 'running', 'Flux run started. Counting events to 1000.')

for event_number in range(1, 1001):
    print(event_number)

update_step(4, 'success', 'Flux run finished at 1000 events.')
