"""bal.py REEL : voice over background, line by line, and what is behind it."""
import json,sys; r=sys.argv[1]
b=json.load(open(r+'/audio/balance_by_part.json'));a=json.load(open(r+'/audio/balance.json')); v=[x[0] for x in a.values()]; print('avg',round(sum(v)/len(v),1),'lowest',round(min(v),1))
print({i:round(a[i][0],1) for i in a}); print('music',{i:round(b['music'][i],1) for i in a}); print('fx',{i:round(b['effects'][i],1) for i in a})
