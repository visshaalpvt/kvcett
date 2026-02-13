import sys, os
sys.stdout = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'guardian_demo_output.txt'), 'w', encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_guardian_demo import run
run()
sys.stdout.close()
