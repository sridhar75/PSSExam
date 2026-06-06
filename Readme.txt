Navigate to the folder

Run these commands
1. source .venv/bin/activate
2. python3 PSSExam.py

==========or===========

Alternatively, go to the folder and run the below command
chmod +x run.command

then when you double click on run.command, it will run the program for you.
===========================

Step 1 — Verify the venv was created correctly



bash
ls ~/documents/PSSEXAM/.venv/bin/You should see python, python3, pip, pip3 listed. If pip is missing, the venv was created without it.
Step 2 — Recreate the venv properly (safest fix)



bash
cd ~/documents/PSSEXAM
python3 -m venv .venv --clearStep 3 — Activate and install



bash
source .venv/bin/activate
pip install pickAfter activation your prompt should show (PSSEXAM) prefix — it looks like it already does in your screenshot, so the activation worked. The problem is pip itself is missing from the venv.
[2:07 PM]i did step 2 and step 3