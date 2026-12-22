import os,sys,json,statistics as st,math,re
from pathlib import Path as F
O=F('build')
def j(file):return json.loads(F(file).read_text())
