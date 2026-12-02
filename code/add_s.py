import re,sys
CS_BASES={'\\Mt':{'','c'},'\\Nt':{'','c'},'\\Xt':{'','\\Theta','1'},'\\Yt':{'','\\Theta','1'},
 '\\So':{''},'\\Si':{''},'\\To':{''},'\\Ti':{''},'\\Theta':{'','r','\\star','\\Delta','1','2'},
 '\\Lambda':{''},'\\Delta':{''},'\\Phi':{'F','L'},'\\Hcl':{'','0'},'\\Psi':{'1','2'}}
L_BASES={'P':{''},'C':{'','0','\\Theta','r','y','\\Theta_1','\\Theta_2'},'K':{''},'G':{''},'N':{''},'M':{''},
 'X':{'','\\Theta','c'},'Y':{'','\\Theta','c'},'S':{''},'T':{''},'U':{'','\\Theta','0'},'V':{''},'W':{''},'Z':{''}}
ARG_CMDS={'\\vb','\\bs','\\mathrm','\\operatorname','\\label','\\cref','\\Cref','\\eqref','\\cite','\\text','\\emph',
 '\\mathcal','\\mathbb','\\tilde','\\hat','\\mathsf','\\begin','\\end','\\textbf','\\stab','\\ref'}
EVAL=re.compile(r'^\s*(s|z|p|s_0|\\infty|j\\omega(_0)?|-?\d+(\.\d+)?|1\.5|0)\s*$')
tok_re=re.compile(r'\\[a-zA-Z]+|\\.|[a-zA-Z]|\d|\s+|.',re.S)
def group_end(toks,i):
    # toks[i] == '{' ; return index after matching '}'
    d=0
    for j in range(i,len(toks)):
        if toks[j]=='{': d+=1
        elif toks[j]=='}':
            d-=1
            if d==0: return j+1
    return len(toks)
def paren_content(toks,i):
    d=0
    for j in range(i,len(toks)):
        if toks[j]=='(': d+=1
        elif toks[j]==')':
            d-=1
            if d==0: return ''.join(toks[i+1:j])
    return None
def process_math(m, lower=False):
    toks=tok_re.findall(m); out=[]; i=0; n=len(toks)
    bases=dict(L_BASES)
    if lower: bases.update({'g':{''},'f':{''},'h':{''}})
    while i<n:
        t=toks[i]
        if t in ARG_CMDS:
            out.append(t); i+=1
            while i<n and toks[i].isspace(): out.append(toks[i]); i+=1
            if i<n and toks[i]=='{':
                e=group_end(toks,i); out.extend(toks[i:e]); i=e
            elif i<n and toks[i]=='(' and t=='\\stab':
                pass
            elif i<n: out.append(toks[i]); i+=1
            continue
        allowed=None
        if t in CS_BASES: allowed=CS_BASES[t]
        elif t in bases and (i==0 or not (toks[i-1].startswith('\\') and len(toks[i-1])==1)): allowed=bases[t]
        if allowed is None:
            out.append(t); i+=1; continue
        # gather subscript
        j=i+1; sub=''
        if j<n and toks[j]=='_':
            k=j+1
            if k<n and toks[k]=='{':
                e=group_end(toks,k); sub=''.join(toks[k+1:e-1]); k=e
            elif k<n: sub=toks[k]; k+=1
            j=k
        if sub not in allowed:
            out.extend(toks[i:j]); i=j; continue
        # primes
        while j<n and toks[j]=="'": j+=1
        atom=''.join(toks[i:j])
        # already evaluated?
        k=j
        if k<n and toks[k]=='(':
            c=paren_content(toks,k)
            if c is not None and EVAL.match(c):
                out.append(atom); i=j; continue
        out.append(atom+'(s)'); i=j
    return ''.join(out)
def process(text, lower=False):
    # protect titles and labels
    prot=[]
    def keep(mo): prot.append(mo.group(0)); return f'\x00{len(prot)-1}\x00'
    text=re.sub(r'\\(chapter|section)\{(?:[^{}]|\{[^{}]*\{[^{}]*\}[^{}]*\}|\{[^{}]*\})*\}',keep,text)
    text=re.sub(r'\\begin\{(theorem|proposition|lemma|corollary|definition|example|remark)\}\[(?:[^\[\]]|\{[^{}]*\})*\]',keep,text)
    text=re.sub(r'\\stab\(P\)',keep,text)
    # math regions
    out=[];i=0
    disp=re.compile(r'\\begin\{(equation\*?|align\*?|gather\*?|alignat\*?)\}.*?\\end\{\1\}',re.S)
    pos=0; res=''
    for mo in disp.finditer(text):
        res+=process_inline(text[pos:mo.start()],lower)+process_math(mo.group(0),lower); pos=mo.end()
    res+=process_inline(text[pos:],lower)
    res=re.sub('\x00(\\d+)\x00',lambda mo: prot[int(mo.group(1))],res)
    return res
def process_inline(t,lower):
    parts=re.split(r'(?<!\\)(\$)',t); out=[]; inm=False
    for p in parts:
        if p=='$': inm=not inm; out.append(p); continue
        out.append(process_math(p,lower) if inm else p)
    return ''.join(out)
if __name__=='__main__':
    for f in sys.argv[1:]:
        s=open(f).read()
        s=s.replace(r'\Hcl(P,C_\Theta)',r'\Hcl').replace(r'\Hcl(P,C)',r'\Hcl')
        s=process(s, lower=f.endswith('ch1.tex'))
        open(f,'w').write(s)
