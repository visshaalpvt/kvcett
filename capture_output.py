"""Write demo output to a file for viewing."""
import sys, os
sys.stdout = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'demo_output.txt'), 'w', encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_demo import run
run()
sys.stdout.close()
print("Done - output written to demo_output.txt", file=sys.stderr)
