import sys, os, runpy; os.environ['CAM'] = 'high'
import sk, scene
scene.shoot = lambda out: sk.draw('w_hands', 1.9, .8, .9)
sys.argv = ['hands.py', 'x', '1400', '640', '20', '.0025']; runpy.run_path('/tmp/claude-0/s/480884139152/scratchpad/flesh/hands.py', run_name='__main__')
