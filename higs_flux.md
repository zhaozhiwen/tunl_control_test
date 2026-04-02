# higs_flux

this is instruction for an agent to run flux measurement at HIGS

## preparation 

confirm with your user about the following items before you do the flux measurement

1. is everything needed ready?

##  flux measurement steps

The following flux measurement steps should be execute in its order. 
For any step returns positive or normal results, you should proceed to the next step. 
For any step returns negative or abnormal results, you should hold off for user instruction to abort or proceed to the next step.

1. read beam status by running code "beam_check.py". 
2. set the upstream attenuator using "attenuator_upstrem.py" and return its status
3. set the downstream attenuator using "attenuator_downstrem.py" and return its status
4. start data taking using "flux_run.py" and take 1000 events, then stop data taking using "flux_stop.py"
5. rename the flux run data as "flux_date_time.root" with date and time replaced by current time stamp.
6. analyze the run data using "flux_analysis.py" using python or "flux_analysis.C" using CERN root, the analysis result is stored in "flux_date_time_output.md" and "flux_date_time.pdf"
7. read the texts in "flux_date_time_output.md" and plots in "flux_date_time_output.pdf" and send your report to your user by messages and emails
8. wait for your user responses to tag this measurement as "success" or "failure" and record it in thg log file "flux_log.md" with flux_date_time and tag
9. wait for your user responses to stop or repeat the measurement

## note

If you are an subagent called by another agent to do the flux measurement. Report your feedback back for every step promptly.

