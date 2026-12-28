import json,re,sys,collections
L=[l.strip() for l in open(sys.argv[1])]
a=next(i for i,l in enumerate(L) if l=='88-Pin QFN pinout port for CYUSB331X and CYUSB332X')
t=L[a:a+1200]; got={}
for i,l in enumerate(t):
    m=re.match(r'^((?:US|DS\d|RREF|XTL|MODE_SEL|I2C|RESET|SUSPEND|VBUS|RESERVED|AVDD|DVDD|VDD|GND)[A-Z0-9_]*(\[\d\])?)(\[\d(,\s*\d)?\])?$',l)
    if not m: continue
    name=m[1]
    if name.startswith(('I2C','MODE')): pass
    else: name=re.sub(r'\[\d\]$','',name)
    for k in t[i+1:i+4]:
        if re.fullmatch(r'\d{1,2}(\s*,\s*\d{1,2})*,?',k):
            for n in re.findall(r'\d+',k): got.setdefault(int(n),name)
            break
j={int(k):v for k,v in json.load(open(sys.argv[2]))['pins'].items()}
norm=lambda s:re.sub(r'\[\d\]$','',s) if not s.startswith('MODE') else s
bad=[(n,got[n],j[n]) for n in sorted(got) if n in j and norm(got[n])!=norm(j[n])]
print('datasheet pins parsed',len(got),'mismatch',bad,'not parsed',sorted(set(j)-set(got)))
