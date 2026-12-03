import json,sys,re,os
import pfade
SC=pfade.wandle(r"D:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\Arbeitsdateien\source\scribe")
def words(take):
    d=json.load(open(os.path.join(SC,f"{take}.json"),encoding="utf-8"))
    return [w for w in d["words"] if w["type"]=="word"]
if __name__=="__main__":
    take,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
    ws=[w for w in words(take) if a<=w["start"]<=b]
    out=[];prev=None
    for w in ws:
        if prev and w["start"]-prev["end"]>0.3: out.append(f"\n  [{w['start']-prev['end']:.2f}s] ")
        out.append(f"{w['text']}@{w['start']:.2f} ")
        prev=w
    print("".join(out))
