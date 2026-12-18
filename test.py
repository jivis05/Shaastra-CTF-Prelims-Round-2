import socket, re

HOST, PORT = "34.14.161.157", 5002
PROMPT = b"Move>"
OPP   = {"w":"s","s":"w","a":"d","d":"a"}
DELTA = {"w":(0,-1),"s":(0,1),"a":(-1,0),"d":(1,0)}

def recv_until_prompt(s):
    buf=b""; s.settimeout(6)
    while True:
        try: c=s.recv(4096)
        except socket.timeout: break
        if not c: return buf.decode(errors="replace"), True
        buf+=c
        if buf.rstrip().endswith(PROMPT): break
    return buf.decode(errors="replace"), False

def connect():
    s=socket.create_connection((HOST,PORT),timeout=10); t,_=recv_until_prompt(s); return s,t
def send(s,m): s.sendall((m+"\n").encode()); return recv_until_prompt(s)

def classify(text, closed):
    low=text.lower()
    if "shaastra{" in low: return "flag"
    if closed: return "death"
    if "moved" in low and "exit" in low: return "move"
    if "blocked" in low or "wall" in low: return "wall"
    return "death"   # any other message = trap / death

def solve():
    s,text=connect(); print(text.strip())
    path=[]; pos=(0,0); dead={}; walls={}; visited={pos}
    for _ in range(5000):
        if "shaastra{" in text.lower():
            m=re.search(r"Shaastra\{[^}]*\}",text); print("\nFLAG:",m.group(0) if m else text); return
        d=dead.setdefault(pos,set()); w=walls.setdefault(pos,set()); move=None
        for c in ["w","a","s","d"]:
            nxt=(pos[0]+DELTA[c][0],pos[1]+DELTA[c][1])
            if c in d or c in w or nxt in visited: continue
            move=c; break
        if move is None:
            if not path: print("\nExplored everything, no flag."); return
            b=OPP[path.pop()]; text,_=send(s,b)
            print("<< "+b+"  "+text.strip().splitlines()[0][:50])
            pos=(pos[0]+DELTA[b][0],pos[1]+DELTA[b][1]); continue
        text,closed=send(s,move)
        print(">> "+move+"  "+(text.strip().splitlines()[0][:50] if text.strip() else "(closed)"))
        k=classify(text,closed)
        if k=="flag":
            m=re.search(r"Shaastra\{[^}]*\}",text); print("\nFLAG:",m.group(0) if m else text); return
        if k=="move":
            path.append(move); pos=(pos[0]+DELTA[move][0],pos[1]+DELTA[move][1]); visited.add(pos)
        elif k=="wall":
            w.add(move)
        else:
            dead.setdefault(pos,set()).add(move); s.close(); s,text=connect()
            for mv in path: text,_=send(s,mv)
    print("\nStopped after 5000 steps.")

solve()