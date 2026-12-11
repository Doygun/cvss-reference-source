W = dict(AV=dict(N=.85, A=.62, L=.55, P=.2), AC=dict(L=.77, H=.44), UI=dict(N=.85, R=.62), CIA=dict(H=.56, L=.22, N=0.))
PR = dict(U=dict(N=.85, L=.62, H=.27), C=dict(N=.85, L=.68, H=.5))
KEYS = ("AV", "AC", "PR", "UI", "S", "C", "I", "A")
def roundup(x):
    i = round(x*100000)
    return i/100000 if i % 10000 == 0 else (i//10000+1)/10
def score(v):
    c = v["S"] == "C"
    iss = 1-(1-W["CIA"][v["C"]])*(1-W["CIA"][v["I"]])*(1-W["CIA"][v["A"]])
    imp = 7.52*(iss-.029)-3.25*(iss-.02)**15 if c else 6.42*iss
    ex = 8.22*W["AV"][v["AV"]]*W["AC"][v["AC"]]*PR[v["S"]][v["PR"]]*W["UI"][v["UI"]]
    return 0. if imp <= 0 else roundup(min((1.08 if c else 1)*(imp+ex), 10))
def tier(s):
    return "NONE" if s == 0 else "LOW" if s < 4 else "MEDIUM" if s < 7 else "HIGH" if s < 9 else "CRITICAL"
