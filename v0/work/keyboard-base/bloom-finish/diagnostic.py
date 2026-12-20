import pickle, sys
f=pickle.load(open(sys.argv[1]+'/01/layers.pkl','rb'))
for h,s in f.items():
 if h<62.02 or h>63.02:continue
 print(h,[(r[4],round(float(r[1]+(r[3]-r[1])*(135-r[0])/(r[2]-r[0])),2)) for r in s if min(r[2],r[0])<135<=max(r[2],r[0])])
