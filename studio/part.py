import sys,subprocess,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent))
from render import work,load,FPS
r=pathlib.Path(sys.argv[1]).resolve(); N=round(load(r).T.total*FPS); e=[round(N*i/9) for i in range(10)]
for i in map(int,sys.argv[2].split(',')): work((str(r),i,e[i],e[i+1],17)); print('part',i,e[i],e[i+1])
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(r/'work/parts.txt'),'-c:v','copy','-movflags','+faststart','-t',f'{N/FPS:.3f}',str(r/'work/film.mp4')],check=True)
